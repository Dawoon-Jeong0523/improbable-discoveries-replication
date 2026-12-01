#!/usr/bin/env python3
"""PPPL of the paper and patent abstracts of the patent-paper pair table (all tokens, sliding windows).

    python src/scoring/score_ppp.py --build-docs                                  # frozen document lists (CPU)
    python src/scoring/score_ppp.py --plan                                        # done / to do, no GPU
    python src/scoring/score_ppp.py --side patent --model Pat_BERT_filing --year 1995
    python src/scoring/score_ppp.py --side paper  --model OA_BERT --year 1995 --consolidate-only

DOCUMENT SET. pairs.ppp_links (PPP_df_wabstract.parquet: paperid, patent_id, paper_abstract, patent_abstract,
paper_year, filing_year, grant_year, ...) de-duplicated to one row per document: paperid (OpenAlex W...) with its
publication year, patent_id (PatentsView) with its filing year (NB_PATENT_CLOCK=grant: grant year), abstracts of
>= 10 whitespace words, cohorts 1980-2025 (1980 is the first cohort with a pre-event checkpoint of a chain that starts
in 1976; NB_DOCS_YEAR_MIN / NB_DOCS_YEAR_MAX change the span of a new list). The lists are written once to
<scores.ppp_docs>/{paper_paper_year,patent_filing_year}.parquet and reused; --build-docs --force rebuilds them.

CHECKPOINT. MODEL_LAG = 1: cohort t is scored by checkpoint t-1 (allow_previous=False, asserted). Filing-trained
patent chains are scored on the filing clock only.

OUTPUT. <scores.ppp>/<model>/paper_<year>.parquet and <scores.ppp>/<model>/clock_<clock>/patent_<year>.parquet
(schema in kernel.py), parts every 2,000 documents under <scores.ppp>/_parts/. NB_OUT_ROOT replaces scores.ppp.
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

SIDE_MODELS = {"paper": ["OA_BERT", "OA_SciBERT"],
               "patent": ["Pat_BERT", "Pat_PatBERT", "Pat_BERT_filing", "Pat_PatBERT_filing"]}
MODEL_DIR = {m: str(chain_dir(m)) for ms in SIDE_MODELS.values() for m in ms}

PATENT_CLOCK = os.environ.get("NB_PATENT_CLOCK", "filing")
assert PATENT_CLOCK in ("filing", "grant")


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


YEAR_COL = {"paper": "paper_year",
            "patent": "filing_year" if PATENT_CLOCK == "filing" else "grant_year"}
ID_COL = {"paper": "paperid", "patent": "patent_id"}
ABS_COL = {"paper": "paper_abstract", "patent": "patent_abstract"}

MODEL_LAG = 1          # cohort t is scored by the checkpoint trained through t-1
FLUSH_EVERY = 2000
YEAR_MIN = int(os.environ.get("NB_DOCS_YEAR_MIN", "1980"))
YEAR_MAX = int(os.environ.get("NB_DOCS_YEAR_MAX", "2025"))

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_MASK = K.default_batch_mask(DEVICE)

OUT_ROOT = os.environ.get("NB_OUT_ROOT") or str(external("scores.ppp", must_exist=False))
DOCS_DIR = str(external("scores.ppp_docs", must_exist=False))


# ── Document lists ───────────────────────────────────────────────────────────────────────────────────────────────
def docs_path(side):
    return f"{DOCS_DIR}/{side}_{YEAR_COL[side]}.parquet"


def build_docs(side, force=False, verbose=True):
    """De-duplicate the pair table down to one row per document, with its year; written once and reused."""
    os.makedirs(DOCS_DIR, exist_ok=True)
    p = docs_path(side)
    if os.path.exists(p) and not force:
        if verbose:
            print(f"  docs list present: {p}")
        return p
    idc, absc, yc = ID_COL[side], ABS_COL[side], YEAR_COL[side]
    d = pq.read_table(str(external("pairs.ppp_links")), columns=[idc, absc, yc]).to_pandas()
    n0 = len(d)
    d = d.dropna(subset=[idc, absc, yc])
    d[idc] = d[idc].astype(str)
    d = d[d[absc].astype(str).str.split().str.len() >= K.MIN_WORDS]
    d[yc] = d[yc].astype(int)
    d = d[(d[yc] >= YEAR_MIN) & (d[yc] <= YEAR_MAX)]
    d = d.drop_duplicates(idc).reset_index(drop=True)
    d = d.rename(columns={idc: "doc_id", absc: "abstract", yc: "year"})
    d.to_parquet(p, index=False, compression=K.COMPRESSION)
    if verbose:
        print(f"  {side}: {n0:,} pairs -> {len(d):,} distinct documents in {YEAR_MIN}-{YEAR_MAX} "
              f"(years {d.year.min()}-{d.year.max()})  -> {p}")
    del d
    gc.collect()
    return p


def load_docs(side, year=None):
    d = pd.read_parquet(docs_path(side))
    return d[d.year == year].reset_index(drop=True) if year is not None else d


# ── Shards ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _clock_tag(side):
    return f"clock_{PATENT_CLOCK}" if side == "patent" else ""


def part_dir(side, model, year):
    tag = _clock_tag(side)
    return f"{OUT_ROOT}/_parts/{model}_{side}_{tag + '_' if tag else ''}{year}"


def final_path(side, model, year):
    tag = _clock_tag(side)
    return f"{OUT_ROOT}/{model}{'/' + tag if tag else ''}/{side}_{year}.parquet"


def shard_is_done(side, model, year, n_expected=None, quiet=False):
    f = final_path(side, model, year)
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


def score_shard(side, model, year, mgr, used, bar):
    docs = load_docs(side, year)
    pdir = part_dir(side, model, year)
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(os.path.dirname(final_path(side, model, year)), exist_ok=True)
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


def consolidate(side, model, year):
    parts = sorted(glob.glob(f"{part_dir(side, model, year)}/part_*.parquet"))
    if not parts:
        print(f"    no parts for {side} {model} {year}")
        return 0
    return K.consolidate_parts(parts, final_path(side, model, year))[0]


def plan(sides, models, rate=0.401):
    print(f"patent clock: {PATENT_CLOCK}_year   (paper: paper_year)")
    print(f"output     : {OUT_ROOT}\n")
    todo_total = 0
    for side in sides:
        build_docs(side)
        docs = load_docs(side)
        ys = sorted(docs.year.unique())
        for model in models:
            if model not in SIDE_MODELS[side]:
                continue
            ck = set(get_available_years(MODEL_DIR[model]))
            if not ck:
                print(f"  {side:<7} {model:<19} NO CHECKPOINTS at {MODEL_DIR[model]}")
                continue
            n_done = n_todo = n_wait = 0
            years_todo = []
            for y in ys:
                cnt = int((docs.year == y).sum())
                if (y - MODEL_LAG) not in ck:
                    n_wait += cnt
                    continue
                if shard_is_done(side, model, y, cnt, quiet=True):
                    n_done += cnt
                else:
                    n_todo += cnt
                    years_todo.append(y)
            todo_total += n_todo
            ckl = sorted(ck)
            print(f"  {side:<7} {model:<19} {len(ys)} cohorts  done {n_done:>8,}  to do {n_todo:>8,}  "
                  f"({len(years_todo)} cohorts)" + (f"  waiting on training {n_wait:,}" if n_wait else "")
                  + f"   ckpt {ckl[0]}-{ckl[-1]}")
            if years_todo:
                print(f"      years: {years_todo[0]}..{years_todo[-1]}")
    print(f"\n{todo_total:,} scorings to run  ~{K.fmt_dur(todo_total * rate)} of GPU time at {rate:.3f} s/doc")
    return todo_total


def todo_years(side, model, lo=None, hi=None):
    """Cohorts still to do, largest first, colon-separated (array order: the biggest cohort starts first)."""
    build_docs(side, verbose=False)
    docs = load_docs(side)
    ck = set(get_available_years(MODEL_DIR[model]))
    if not ck:
        print(f"[reserve] {model}: no checkpoints yet, assuming 1976-2025", file=sys.stderr)
        ck = set(range(1976, 2026))
    todo = []
    for y in sorted(docs.year.unique()):
        if (lo is not None and y < lo) or (hi is not None and y > hi):
            continue
        n = int((docs.year == y).sum())
        if (int(y) - MODEL_LAG) not in ck:
            continue
        if not shard_is_done(side, model, int(y), n, quiet=True):
            todo.append((n, int(y)))
    todo.sort(reverse=True)
    return ":".join(str(y) for _, y in todo)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--side", choices=["paper", "patent"])
    ap.add_argument("--model")
    ap.add_argument("--year", type=int)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--build-docs", action="store_true")
    ap.add_argument("--todo-years", action="store_true", help="with --side/--model: cohorts left, colon-separated")
    ap.add_argument("--year-min", type=int, help="with --todo-years: cap the cohort span")
    ap.add_argument("--year-max", type=int, help="with --todo-years: cap the cohort span")
    ap.add_argument("--consolidate-only", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if a.build_docs:
        for s in ("paper", "patent"):
            build_docs(s, force=a.force)
        return 0
    if a.plan:
        sides = [a.side] if a.side else ["paper", "patent"]
        models = [a.model] if a.model else [m for s in sides for m in SIDE_MODELS[s]]
        plan(sides, models)
        return 0
    if a.todo_years:
        print(todo_years(a.side, a.model, a.year_min, a.year_max))
        return 0

    if not (a.side and a.model and a.year):
        ap.error("--side, --model and --year are required (or use --plan / --build-docs)")
    if a.model not in SIDE_MODELS[a.side]:
        ap.error(f"{a.model} is not a {a.side} model: {SIDE_MODELS[a.side]}")
    check_clock(a.model)

    build_docs(a.side)
    docs = load_docs(a.side, a.year)
    print(f"device : {DEVICE}{' - ' + torch.cuda.get_device_name(0) if DEVICE.type == 'cuda' else ''}")
    print(f"cohort : {a.side} {a.year}  ({len(docs):,} docs)  ->  {a.model} @ {a.year - MODEL_LAG}")
    print(f"output : {final_path(a.side, a.model, a.year)}")

    if a.consolidate_only:
        consolidate(a.side, a.model, a.year)
        return 0 if K.verify(final_path(a.side, a.model, a.year), f"{a.side} {a.model} {a.year}") else 1
    if not len(docs):
        print("  no documents in this cohort")
        return 0
    if shard_is_done(a.side, a.model, a.year, len(docs)) and not a.force:
        print("  already complete - skipping")
        return 0

    mgr = AnnualMLMManager(MODEL_DIR[a.model], DEVICE, a.model)
    want = a.year - MODEL_LAG
    used = mgr.load_year(want, allow_previous=False)
    assert used is not None, (f"checkpoint {want} does not exist in {MODEL_DIR[a.model]}: this cohort is not "
                              f"scoreable yet.")
    assert used == want, f"asked {want}, got {used}"
    mgr.model.eval()

    t0 = time.time()
    bar = tqdm(total=len(docs), unit="doc", desc=f"{a.side} {a.year}", smoothing=0.02, dynamic_ncols=True)
    n = score_shard(a.side, a.model, a.year, mgr, used, bar)
    bar.close()
    mgr.unload()
    print(f"  scored {n:,} in {K.fmt_dur(time.time() - t0)}")
    consolidate(a.side, a.model, a.year)
    return 0 if K.verify(final_path(a.side, a.model, a.year), f"{a.side} {a.model} {a.year}") else 1


if __name__ == "__main__":
    sys.exit(main())
