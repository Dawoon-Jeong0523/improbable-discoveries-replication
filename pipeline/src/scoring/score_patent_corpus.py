#!/usr/bin/env python3
"""PPPL of every patent in the patent training corpus, one cohort per run (all tokens, sliding windows).

    python src/scoring/score_patent_corpus.py --plan                                # done / to do, no GPU
    python src/scoring/score_patent_corpus.py --model Pat_BERT_filing --year 1995   # one cohort
    python src/scoring/score_patent_corpus.py --model Pat_BERT_filing --year 1995 --consolidate-only

DOCUMENT SET. training_corpora.patent_<clock>_year/patents_<year>.parquet, clock = NB_PATENT_CLOCK (filing by
default): every utility patent the chain was trained on, abstracts of >= 10 whitespace words, de-duplicated on
patent_id. The cohort year is the file's year (filing year under the filing clock).

CLOCK AND CHAIN. Pat_BERT_filing (trained on filing-year cohorts) is scored on filing cohorts only; scoring a grant
cohort with it is refused (a filing checkpoint t has seen every patent filed through t). Pat_BERT (trained on
grant-year cohorts) may be scored on either clock (grant runs are a robustness check).

WHICH CHECKPOINT SCORES WHICH COHORT. NB_MODEL_LAG=1 (default): cohort t is scored by checkpoint t-1, loaded with
allow_previous=False and asserted to be exactly t-1. NB_MODEL_LAG=0 is the in-sample variant and writes to its own
directory.

PRECISION. Matmuls run in TF32 on the GPU by default (NB_TF32=1), the setting of the production run; NB_TF32=0
restores full fp32. Log-softmax is fp32 either way.

OUTPUT. <scores.root>/PatentCorpus/<model>/clock_<clock>/patent_<year>.parquet (schema in kernel.py); parts are
flushed every 2,000 documents under <scores.root>/PatentCorpus/_parts/ and a restart skips the ids already flushed.
NB_OUT_ROOT replaces <scores.root>/PatentCorpus.
"""
from __future__ import annotations

import argparse
import gc
import glob
import os
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
import torch
from tqdm.auto import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.chains import chain_dir  # noqa: E402
from scitech.config import external  # noqa: E402
from scoring import kernel as K  # noqa: E402
from scoring.model_manager import AnnualMLMManager, get_available_years  # noqa: E402

SIDE_MODELS = {"patent": ["Pat_BERT", "Pat_BERT_filing"]}
MODEL_DIR = {m: str(chain_dir(m)) for m in SIDE_MODELS["patent"]}

PATENT_CLOCK = os.environ.get("NB_PATENT_CLOCK", "filing")
assert PATENT_CLOCK in ("filing", "grant")
CORPUS_DIR = str(external(f"training_corpora.patent_{PATENT_CLOCK}_year", must_exist=False))


def check_clock(model):
    """A filing-trained chain is only pre-event over filing cohorts."""
    if not model.startswith("Pat_"):
        return
    want = "filing" if model.endswith("_filing") else "grant"
    if want == "filing" and PATENT_CLOCK != "filing":
        raise SystemExit(
            f"[ERROR] {model} is trained on FILING-year cohorts but NB_PATENT_CLOCK="
            f"{PATENT_CLOCK}.\n        Scoring a grant cohort with it breaks the pre-event "
            f"guarantee. Set NB_PATENT_CLOCK=filing.")


ID_COL, ABS_COL = "patent_id", "abstract"

MODEL_LAG = int(os.environ.get("NB_MODEL_LAG", "1"))   # 1 = pre-event, 0 = in-sample
assert MODEL_LAG in (0, 1), f"NB_MODEL_LAG must be 0 or 1, got {MODEL_LAG}"
USE_TF32 = os.environ.get("NB_TF32", "1") == "1"
if USE_TF32 and torch.cuda.is_available():
    torch.set_float32_matmul_precision("high")
    torch.backends.cudnn.allow_tf32 = True
FLUSH_EVERY = 2000

# The chain starts at 1976, so with MODEL_LAG=1 the first scorable cohort is 1977.
YEAR_MIN = 1976 + MODEL_LAG
YEAR_MAX = 2025

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_MASK = K.default_batch_mask(DEVICE)

_TAG = "PatentCorpus" if MODEL_LAG == 1 else "PatentCorpus_insample"
OUT_ROOT = os.environ.get("NB_OUT_ROOT") or os.path.join(str(external("scores.root", must_exist=False)), _TAG)


# ── Documents ────────────────────────────────────────────────────────────────────────────────────────────────────
def corpus_path(year):
    return f"{CORPUS_DIR}/patents_{year}.parquet"


def corpus_years():
    return sorted(y for y in range(YEAR_MIN, YEAR_MAX + 1) if os.path.exists(corpus_path(y)))


def check_corpus(verbose=True):
    """The corpus is already one file per cohort with one row per patent; nothing is materialised."""
    ys = corpus_years()
    if not ys:
        raise SystemExit(f"[ERROR] no corpus at {CORPUS_DIR}\n"
                         f"        build it:  python src/training/build_patent_corpus.py --clock {PATENT_CLOCK}")
    if verbose:
        print(f"  corpus: {CORPUS_DIR}  ({len(ys)} cohort years {ys[0]}-{ys[-1]}, clock {PATENT_CLOCK}_year)")
    return CORPUS_DIR


def _read_year(year, keep_text):
    """One cohort, >= MIN_WORDS whitespace words, de-duplicated on patent_id; streamed in row batches."""
    pf = pq.ParquetFile(corpus_path(year))
    keep = []
    for b in pf.iter_batches(batch_size=50_000, columns=[ID_COL, ABS_COL]):
        d = b.to_pandas()
        d = d.dropna(subset=[ID_COL, ABS_COL])
        d[ID_COL] = d[ID_COL].astype(str)
        d = d[d[ABS_COL].astype(str).str.split().str.len() >= K.MIN_WORDS]
        keep.append(d if keep_text else d[[ID_COL]])
        del d, b
    d = (pd.concat(keep, ignore_index=True) if keep
         else pd.DataFrame({ID_COL: pd.Series(dtype=str), ABS_COL: pd.Series(dtype=str)}))
    del keep
    return d.drop_duplicates(ID_COL).reset_index(drop=True)


def year_counts():
    """{year: n_docs after the MIN_WORDS filter}."""
    out = {}
    for y in corpus_years():
        out[y] = len(_read_year(y, keep_text=False))
        gc.collect()
    return out


def load_docs(year):
    d = _read_year(year, keep_text=True)
    d = d.rename(columns={ID_COL: "doc_id", ABS_COL: "abstract"})
    d["year"] = int(year)
    return d[["doc_id", "abstract", "year"]]


# ── Shards: <OUT_ROOT>/<model>/clock_<clock>/patent_<year>.parquet, parts in <OUT_ROOT>/_parts/ ─────────────────
def part_dir(model, year):
    return f"{OUT_ROOT}/_parts/{model}_patent_clock_{PATENT_CLOCK}_{year}"


def final_path(model, year):
    return f"{OUT_ROOT}/{model}/clock_{PATENT_CLOCK}/patent_{year}.parquet"


def shard_is_done(model, year, n_expected=None, quiet=False):
    """Complete only if the final parquet opens AND holds every document of the cohort."""
    f = final_path(model, year)
    if not os.path.exists(f):
        return False
    try:
        n = pq.ParquetFile(f).metadata.num_rows
    except Exception:
        if not quiet:
            print(f"  [warn] {os.path.basename(f)} unreadable -> will be rescored")
        return False
    if n == 0:
        return False
    return True if n_expected is None else n >= n_expected


def score_shard(model, year, mgr, used, bar):
    docs = load_docs(year)
    pdir = part_dir(model, year)
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(os.path.dirname(final_path(model, year)), exist_ok=True)
    seen, k = K.done_ids(pdir)
    if seen:
        print(f"    resuming: {len(seen):,} docs already in {k} part files")
    rows, n = [], 0
    for r in docs.itertuples(index=False):
        bar.update(1)
        did = str(r.doc_id)
        if did in seen or not K.ok_text(r.abstract):
            continue
        row = K.score_row(did, r.abstract, year, used, mgr.model, mgr.tokenizer, DEVICE, BATCH_MASK)
        if row is None:
            continue
        rows.append(row)
        n += 1
        if n % FLUSH_EVERY == 0:
            k = K.write_part(rows, pdir, k)
            rows = []
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    if rows:
        k = K.write_part(rows, pdir, k)
    return n


def consolidate(model, year):
    parts = sorted(glob.glob(f"{part_dir(model, year)}/part_*.parquet"))
    if not parts:
        print(f"    no parts for patent {model} {year}")
        return 0
    return K.consolidate_parts(parts, final_path(model, year))[0]


# ── Plan ─────────────────────────────────────────────────────────────────────────────────────────────────────────
PATENT_SEC_PER_DOC = 1 / 5.12     # seconds per document at which --plan costs the work


def plan(models, rate=PATENT_SEC_PER_DOC):
    print(f"patent clock: {PATENT_CLOCK}_year   ({'standard' if PATENT_CLOCK == 'filing' else 'ROBUSTNESS CHECK'})")
    print(f"corpus     : {CORPUS_DIR}")
    print(f"output     : {OUT_ROOT}/<model>/clock_{PATENT_CLOCK}/\n")
    check_corpus()
    counts = year_counts()
    ys = sorted(counts)
    todo_total = 0
    for model in models:
        ck = set(get_available_years(MODEL_DIR[model]))
        if not ck:
            print(f"  patent  {model:<16} NO CHECKPOINTS at {MODEL_DIR[model]}")
            continue
        n_done = n_todo = n_wait = 0
        years_todo = []
        for y in ys:
            cnt = int(counts[y])
            if (y - MODEL_LAG) not in ck:
                n_wait += cnt
                continue
            if shard_is_done(model, y, cnt, quiet=True):
                n_done += cnt
            else:
                n_todo += cnt
                years_todo.append(y)
        todo_total += n_todo
        ckl = sorted(ck)
        print(f"  patent  {model:<16} {len(ys)} cohorts  done {n_done:>8,}  to do {n_todo:>8,}  "
              f"({len(years_todo)} cohorts)" + (f"  waiting on training {n_wait:,}" if n_wait else "")
              + f"   ckpt {ckl[0]}-{ckl[-1]}")
        if years_todo:
            print(f"      years: {years_todo[0]}..{years_todo[-1]}")
    print(f"\n{todo_total:,} scorings to run  ~{K.fmt_dur(todo_total * rate)} of GPU time at {rate:.3f} s/doc")
    return todo_total


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default=None, choices=SIDE_MODELS["patent"])
    ap.add_argument("--year", type=int)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--consolidate-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if a.plan:
        plan([a.model] if a.model else SIDE_MODELS["patent"])
        return 0
    if not (a.model and a.year):
        ap.error("--model and --year are required (or use --plan)")
    check_clock(a.model)

    check_corpus()
    docs = load_docs(a.year)
    print(f"device : {DEVICE}{' - ' + torch.cuda.get_device_name(0) if DEVICE.type == 'cuda' else ''}")
    print(f"cohort : patent {a.year}  ({len(docs):,} docs, {PATENT_CLOCK}_year)  ->  {a.model} @ {a.year - MODEL_LAG}")
    print(f"output : {final_path(a.model, a.year)}")

    if a.consolidate_only:
        consolidate(a.model, a.year)
        return 0 if K.verify(final_path(a.model, a.year), f"patent {a.model} {a.year}") else 1
    if not len(docs):
        print("  no documents in this cohort")
        return 0
    if shard_is_done(a.model, a.year, len(docs)) and not a.force:
        print("  already complete - skipping")
        return 0

    mgr = AnnualMLMManager(MODEL_DIR[a.model], DEVICE, a.model)
    want = a.year - MODEL_LAG
    # allow_previous=False: every cohort uses exactly the checkpoint MODEL_LAG years before it, or is not scored
    used = mgr.load_year(want, allow_previous=False)
    assert used is not None, (f"checkpoint {want} does not exist in {MODEL_DIR[a.model]}: this cohort is not "
                              f"scoreable yet.")
    assert used == want, f"asked {want}, got {used}"
    mgr.model.eval()

    t0 = time.time()
    bar = tqdm(total=len(docs), unit="doc", desc=f"patent {a.year}", smoothing=0.02, dynamic_ncols=True)
    n = score_shard(a.model, a.year, mgr, used, bar)
    bar.close()
    mgr.unload()
    print(f"  scored {n:,} in {K.fmt_dur(time.time() - t0)}")
    consolidate(a.model, a.year)
    return 0 if K.verify(final_path(a.model, a.year), f"patent {a.model} {a.year}") else 1


if __name__ == "__main__":
    sys.exit(main())
