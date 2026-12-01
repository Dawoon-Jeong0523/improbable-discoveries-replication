#!/usr/bin/env python3
"""Re-score the pair papers whose abstract was revised (PPP_df_wabstract_rev.parquet), all tokens, sliding windows.

The revised pair table replaces each paper abstract, wherever possible, by the exact string the paper chains were
trained on (paper_abstract_orig keeps the original). Only papers whose text moved are re-scored:

  DOCUMENT SET  one row per distinct paperid of pairs.ppp_links_rev with paper_year 1980-2025, a revised abstract of
                >= 10 words, and token-set Jaccard(original, revised) <= JACCARD_MAX (0.9; word sets after strip /
                lower / whitespace collapse). A missing original has Jaccard 0, so every filled paper is in. Change
                kinds: no_text, filled, same_after_norm, text_differs. The list is written once to
                <scores.ppp_docs>/paper_rev_paper_year.parquet.
  OUTPUT        <scores.ppp_rev>/<model>/paper_<year>.parquet, the schema of scores.ppp, so a re-scored row replaces
                the original row of the same doc_id; scores.ppp is never written. --compare writes
                <scores.ppp_rev>/compare_<model>.csv (original vs revised PPPL).

    python src/scoring/score_ppp_rev.py --build-docs
    python src/scoring/score_ppp_rev.py --plan
    python src/scoring/score_ppp_rev.py --model OA_BERT --year 1995
    python src/scoring/score_ppp_rev.py --compare --model OA_BERT

Chains: OA_BERT and OA_SciBERT; MODEL_LAG = 1 with allow_previous=False, as in score_ppp.py.
"""
from __future__ import annotations

import argparse
import gc
import glob
import os
import re
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.chains import chain_dir  # noqa: E402
from scitech.config import external  # noqa: E402
from scoring import kernel as K  # noqa: E402

MODEL_DIR = {m: str(chain_dir(m)) for m in ("OA_BERT", "OA_SciBERT")}
MODELS = list(MODEL_DIR)
SIDE, ID_COL, ABS_COL, YEAR_COL = "paper", "paperid", "paper_abstract", "paper_year"

MODEL_LAG = 1
FLUSH_EVERY = 2000
YEAR_MIN, YEAR_MAX = 1980, 2025
RATE_S_PER_DOC = 0.401       # seconds per document at which --plan costs the work
JACCARD_MAX = float(os.environ.get("NB_JACCARD_MAX", "0.9"))

OUT_ROOT = os.environ.get("NB_OUT_ROOT") or str(external("scores.ppp_rev", must_exist=False))
DOCS_DIR = str(external("scores.ppp_docs", must_exist=False))
DOCS = f"{DOCS_DIR}/paper_rev_{YEAR_COL}.parquet"

_WS = re.compile(r"\s+")


def rev_path() -> str:
    return str(external("pairs.ppp_links_rev"))


def orig_root() -> str:
    return str(external("scores.ppp"))


def norm(s) -> str:
    """strip, lower, collapse whitespace (what the uncased tokenizer erases anyway)."""
    if not isinstance(s, str):
        return ""
    return _WS.sub(" ", s.strip().lower()).strip()


def jaccard(a: str, b: str) -> float:
    """Token-set Jaccard of two normalised strings; 0 when either is empty."""
    ta, tb = set(a.split()), set(b.split())
    return len(ta & tb) / max(len(ta | tb), 1)


# ── Document list: the changed papers ────────────────────────────────────────────────────────────────────────────
def build_docs(force=False, verbose=True):
    """One row per distinct paper whose abstract changed, with its year and provenance; written once and reused."""
    os.makedirs(DOCS_DIR, exist_ok=True)
    REV = rev_path()
    if os.path.exists(DOCS) and not force:
        if os.path.getmtime(DOCS) < os.path.getmtime(REV):
            print(f"  [WARN] {os.path.basename(DOCS)} is OLDER than the rev parquet: rebuild it "
                  f"(--build-docs --force) before scoring, or the list will not match the file")
        if verbose:
            print(f"  docs list present: {DOCS}")
        return DOCS
    cols = [ID_COL, YEAR_COL, ABS_COL, "paper_abstract_orig", "paper_abstract_source",
            "paper_in_training_corpus", "paper_id_mislink_suspected"]
    d = pq.read_table(REV, columns=cols).to_pandas()
    n_pairs = len(d)
    d = d.drop_duplicates(ID_COL).reset_index(drop=True)
    d[ID_COL] = d[ID_COL].astype(str)
    n_papers = len(d)
    rev_n, orig_n = d[ABS_COL].map(norm), d["paper_abstract_orig"].map(norm)
    has_rev, has_orig = rev_n != "", orig_n != ""
    change = np.select([~has_rev, ~has_orig & has_rev, rev_n == orig_n],
                       ["no_text", "filled", "same_after_norm"], default="text_differs")
    d["change"] = change
    d["jaccard"] = 1.0
    diff = d["change"].isin(["filled", "text_differs"])
    d.loc[diff, "jaccard"] = [jaccard(a, b) for a, b in zip(orig_n[diff], rev_n[diff])]
    d.loc[d["change"] == "no_text", "jaccard"] = np.nan
    d["words"] = d[ABS_COL].map(lambda s: len(s.split()) if isinstance(s, str) else 0)
    d["year_ok"] = pd.to_numeric(d[YEAR_COL], errors="coerce").between(YEAR_MIN, YEAR_MAX)
    moved = diff & (d["jaccard"] <= JACCARD_MAX)
    keep = moved & (d["words"] >= K.MIN_WORDS) & d["year_ok"]
    if verbose:
        print(f"  rev file : {REV}  ({n_pairs:,} pairs, {n_papers:,} distinct papers)")
        for k, n in d["change"].value_counts().items():
            print(f"    {k:<17}{n:>9,}")
        print(f"  Jaccard <= {JACCARD_MAX}: {int(moved.sum()):,} papers; >= {K.MIN_WORDS} words and "
              f"{YEAR_MIN}-{YEAR_MAX}: {int(keep.sum()):,} papers to score")
    out = d.loc[keep, [ID_COL, ABS_COL, YEAR_COL, "change", "jaccard", "paper_abstract_source",
                       "paper_in_training_corpus", "paper_id_mislink_suspected", "words"]].copy()
    out = out.rename(columns={ID_COL: "doc_id", ABS_COL: "abstract", YEAR_COL: "year"})
    out["year"] = out["year"].astype(int)
    out = out.sort_values(["year", "doc_id"]).reset_index(drop=True)
    out.to_parquet(DOCS, index=False, compression=K.COMPRESSION)
    if verbose:
        print(f"  -> {DOCS}")
    del d
    gc.collect()
    return DOCS


def load_docs(year=None):
    d = pd.read_parquet(DOCS)
    return d[d.year == year].reset_index(drop=True) if year is not None else d


# ── Shards ───────────────────────────────────────────────────────────────────────────────────────────────────────
def part_dir(model, year):
    return f"{OUT_ROOT}/_parts/{model}_{SIDE}_{year}"


def final_path(model, year):
    return f"{OUT_ROOT}/{model}/{SIDE}_{year}.parquet"


def shard_is_done(model, year, n_expected=None, quiet=False):
    f = final_path(model, year)
    if not os.path.exists(f):
        return False
    try:
        n = pq.ParquetFile(f).metadata.num_rows
    except Exception:
        if not quiet:
            print(f"  [warn] {os.path.basename(f)} unreadable -> will be rescored")
        return False
    return n > 0 and (n_expected is None or n >= n_expected)


def score_shard(model, year, mgr, used, device, batch_mask, bar):
    import torch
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
        row = K.score_row(did, r.abstract, year, used, mgr.model, mgr.tokenizer, device, batch_mask)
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
        print(f"    no parts for {SIDE} {model} {year}")
        return 0
    return K.consolidate_parts(parts, final_path(model, year))[0]


def verify(model, year):
    """kernel.verify plus the lag check: every row's checkpoint is the cohort year - 1."""
    f = final_path(model, year)
    ok = K.verify(f, f"{SIDE} {model} {year}")
    if not ok:
        return False
    my = pq.read_table(f, columns=["model_year"]).column("model_year").to_numpy()
    lag_ok = bool(((my + MODEL_LAG) == year).all())
    print(f"      lag OK {lag_ok}")
    return lag_ok


def plan(models, rate=RATE_S_PER_DOC):
    from scoring.model_manager import get_available_years
    build_docs(verbose=True)
    docs = load_docs()
    print(f"\noutput : {OUT_ROOT}\ndocs list  : {DOCS}  ({len(docs):,} papers)")
    by = docs.groupby("year").agg(n=("doc_id", "size"), words=("words", "mean"),
                                  filled=("change", lambda s: int((s == "filled").sum())))
    todo_total = 0
    for model in models:
        ck = set(get_available_years(MODEL_DIR[model]))
        n_done = n_todo = n_wait = 0
        years_todo = []
        for y, r in by.iterrows():
            cnt = int(r.n)
            if (int(y) - MODEL_LAG) not in ck:
                n_wait += cnt
                continue
            if shard_is_done(model, int(y), cnt, quiet=True):
                n_done += cnt
            else:
                n_todo += cnt
                years_todo.append(int(y))
        todo_total += n_todo
        print(f"  {model:<12} done {n_done:>7,}  to do {n_todo:>7,} docs in {len(years_todo)} cohorts"
              + (f"  waiting on training {n_wait:,}" if n_wait else "")
              + (f"   years {years_todo[0]}..{years_todo[-1]}" if years_todo else ""))
    print(f"\n{todo_total:,} scorings to run  ~{K.fmt_dur(todo_total * rate)} of GPU time at {rate:.3f} s/doc")
    return todo_total


def todo_years(model):
    """Cohorts still to score for `model`, largest first, as 'y1:y2:...'."""
    from scoring.model_manager import get_available_years
    build_docs(verbose=False)
    docs = load_docs()
    ck = set(get_available_years(MODEL_DIR[model]))
    todo = []
    for y in sorted(docs.year.unique()):
        n = int((docs.year == y).sum())
        if (int(y) - MODEL_LAG) not in ck:
            continue
        if not shard_is_done(model, int(y), n, quiet=True):
            todo.append((n, int(y)))
    todo.sort(reverse=True)
    return ":".join(str(y) for _, y in todo)


def compare(model):
    """For every re-scored paper: original PPPL (scores.ppp) vs revised PPPL, by change kind."""
    docs = load_docs()
    new = [pq.read_table(f, columns=["doc_id", "pppl", "n_tokens", "year", "model_year"]).to_pandas()
           for f in sorted(glob.glob(f"{OUT_ROOT}/{model}/{SIDE}_*.parquet"))]
    if not new:
        print("  nothing scored yet")
        return
    new = pd.concat(new, ignore_index=True).rename(columns={"pppl": "pppl_rev", "n_tokens": "n_tokens_rev"})
    old = []
    for f in sorted(glob.glob(f"{orig_root()}/{model}/{SIDE}_*.parquet")):
        t = pq.read_table(f, columns=["doc_id", "pppl", "n_tokens"]).to_pandas()
        old.append(t[t.doc_id.isin(new.doc_id)])
    old = (pd.concat(old, ignore_index=True).rename(columns={"pppl": "pppl_orig", "n_tokens": "n_tokens_orig"})
           if old else pd.DataFrame(columns=["doc_id", "pppl_orig", "n_tokens_orig"]))
    m = (new.merge(docs[["doc_id", "change", "jaccard", "paper_abstract_source"]], on="doc_id", how="left")
            .merge(old, on="doc_id", how="left"))
    m["log_ratio"] = np.log(m.pppl_rev / m.pppl_orig)
    print(f"{model}: {len(m):,} re-scored papers; {int(m.pppl_orig.notna().sum()):,} had an original score")
    g = m.groupby("change").agg(n=("doc_id", "size"), had_orig=("pppl_orig", lambda s: int(s.notna().sum())),
                                med_pppl_orig=("pppl_orig", "median"), med_pppl_rev=("pppl_rev", "median"),
                                med_log_ratio=("log_ratio", "median"),
                                mean_abs_log_ratio=("log_ratio", lambda s: float(np.nanmean(np.abs(s)))))
    print(g.round(3).to_string())
    out = f"{OUT_ROOT}/compare_{model}.csv"
    m.to_csv(out, index=False)
    print(f"  per-document table -> {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=MODELS)
    ap.add_argument("--year", type=int)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--build-docs", action="store_true")
    ap.add_argument("--todo-years", action="store_true", help="with --model: cohorts left, colon-separated")
    ap.add_argument("--consolidate-only", action="store_true")
    ap.add_argument("--compare", action="store_true")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if a.build_docs:
        build_docs(force=a.force)
        return 0
    if a.plan:
        plan([a.model] if a.model else MODELS)
        return 0
    if a.todo_years:
        if not a.model:
            ap.error("--todo-years needs --model")
        print(todo_years(a.model))
        return 0
    if a.compare:
        for m in ([a.model] if a.model else MODELS):
            compare(m)
        return 0
    if not (a.model and a.year):
        ap.error("--model and --year are required (or --plan / --build-docs / --compare)")

    build_docs(verbose=True)
    docs = load_docs(a.year)
    import torch
    from scoring.model_manager import AnnualMLMManager
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    batch_mask = K.default_batch_mask(device)
    print(f"device : {device}{' - ' + torch.cuda.get_device_name(0) if device.type == 'cuda' else ''}")
    print(f"cohort : {SIDE} {a.year}  ({len(docs):,} changed docs)  ->  {a.model} @ {a.year - MODEL_LAG}")
    print(f"output : {final_path(a.model, a.year)}")

    if a.consolidate_only:
        consolidate(a.model, a.year)
        return 0 if verify(a.model, a.year) else 1
    if not len(docs):
        print("  no documents in this cohort")
        return 0
    if shard_is_done(a.model, a.year, len(docs)) and not a.force:
        print("  already complete - skipping")
        return 0

    mgr = AnnualMLMManager(MODEL_DIR[a.model], device, a.model)
    want = a.year - MODEL_LAG
    used = mgr.load_year(want, allow_previous=False)
    assert used is not None, f"checkpoint {want} does not exist in {MODEL_DIR[a.model]}: cohort not scoreable yet"
    assert used == want, f"asked {want}, got {used}"
    mgr.model.eval()

    from tqdm.auto import tqdm
    t0 = time.time()
    bar = tqdm(total=len(docs), unit="doc", desc=f"{SIDE} {a.year}", smoothing=0.02, dynamic_ncols=True)
    n = score_shard(a.model, a.year, mgr, used, device, batch_mask, bar)
    bar.close()
    mgr.unload()
    print(f"  scored {n:,} in {K.fmt_dur(time.time() - t0)}")
    consolidate(a.model, a.year)
    return 0 if verify(a.model, a.year) else 1


if __name__ == "__main__":
    sys.exit(main())
