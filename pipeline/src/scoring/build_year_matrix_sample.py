#!/usr/bin/env python3
"""Draw the sample of the year matrix from the corpora the chains were trained on.

    python src/scoring/build_year_matrix_sample.py                  # 1,000 per side, cohorts 1980-2020
    python src/scoring/build_year_matrix_sample.py --n 100          # a smaller target (never shrinks a sample)
    python src/scoring/build_year_matrix_sample.py --check          # verify the samples against the training corpora

Three sides, because there are three kinds of chain and each was trained on a differently cohorted corpus. A side is one
sample file, drawn from one training corpus, whose `year` column is that corpus's cohort year:

    side           chains scored with it                 corpus                                    `year` is
    paper          OA_BERT, OA_SciBERT                   training_corpora.paper_by_year_with_id    publication year
    patent_grant   Pat_BERT, Pat_PatBERT                 training_corpora.patent_grant_year        grant year
    patent_filing  Pat_BERT_filing, Pat_PatBERT_filing   training_corpora.patent_filing_year       filing year

The question the year matrix answers is whether a checkpoint recognises text it was trained on, so every sampled document
must be one its chain saw, attached to the year in which the chain saw it: the papers pass the trainer's own filter
(publication date in the file's year, an abstract), and each family of patent chains gets a sample stratified over its own
clock. The other patent clock is joined at scoring time from patentsview.metadata_all.

The target is split as evenly as possible over the cohort years (the remainder goes to years drawn at random). Patents are
drawn uniformly from the whole cohort. Papers are drawn in two stages: one row group of the year's file chosen at random,
then a uniform reservoir draw inside it. A larger target extends a sample and keeps every document already held, so scores
already computed stay valid; --sides limits a run to some of the three sides.

Outputs: scores.contamination/sample_{papers,patents_grant,patents_filing}.csv (id, abstract, year) and
sample_provenance.json.
"""
from __future__ import annotations

import argparse
import gc
import json
import os
import sys
import datetime

from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.config import external  # noqa: E402


def _dir(key: str) -> str:
    return str(external(key, must_exist=False))


# The corpora the trainer reads. Papers: `work_<year>.parquet` is what training opens; the file of the same name under
# paper_by_year_with_id holds the same rows with `openalex_id` added, and _check_paper_parity asserts that the row counts
# match year by year. Patents: one directory per clock; the file's own year is the cohort.
SOURCES = {
    "paper":         {"train": _dir("training_corpora.paper_by_year") + "/work_{year}.parquet",
                      "draw":  _dir("training_corpora.paper_by_year_with_id") + "/work_{year}.parquet",
                      "id": "openalex_id", "out_id": "work_id", "clock": "pub"},
    "patent_grant":  {"train": _dir("training_corpora.patent_grant_year") + "/patents_{year}.parquet",
                      "draw":  _dir("training_corpora.patent_grant_year") + "/patents_{year}.parquet",
                      "id": "patent_id", "out_id": "patent_id", "clock": "grant"},
    "patent_filing": {"train": _dir("training_corpora.patent_filing_year") + "/patents_{year}.parquet",
                      "draw":  _dir("training_corpora.patent_filing_year") + "/patents_{year}.parquet",
                      "id": "patent_id", "out_id": "patent_id", "clock": "filing"},
}
SIDES     = tuple(SOURCES)
PAT_SIDES = tuple(s for s in SIDES if s.startswith("patent"))
PAT_META  = _dir("patentsview.metadata_all")
OUT_DIR   = _dir("scores.contamination")
OUT_CSV   = {"paper":         f"{OUT_DIR}/sample_papers.csv",
             "patent_grant":  f"{OUT_DIR}/sample_patents_grant.csv",
             "patent_filing": f"{OUT_DIR}/sample_patents_filing.csv"}
PROVENANCE = f"{OUT_DIR}/sample_provenance.json"

# The random stream is keyed by name (see side_rng); the grant side's key is "patent".
RNG_KEY = {"paper": "paper", "patent_grant": "patent", "patent_filing": "patent_filing"}

MIN_WORDS = 10          # the scorers' own floor
SEED      = 42
DEFAULT_N = 1000


def ok_text(t) -> bool:
    return isinstance(t, str) and len(t.split()) >= MIN_WORDS


def side_rng(seed: int, side: str, stream: str):
    """An independent generator per (seed, side, stream).

    One shared generator threaded through both sides is NOT enough: the quota split for
    patents then depends on how much randomness the paper draw happened to consume before
    it, so re-running the script after the paper CSV already exists gives patents a
    different quota and `extend` tops the sample up past its target. Seeding by name makes
    every quota a pure function of (seed, side) and the script idempotent."""
    return np.random.default_rng(
        [seed, sum(RNG_KEY.get(side, side).encode()), sum(stream.encode())])


def pick_per_year(n_total: int, years: list[int], rng) -> dict[int, int]:
    """Split n_total as evenly as possible over `years`; the remainder goes to years drawn
    at random, so no cohort is systematically favoured by list order."""
    base, extra = divmod(n_total, len(years))
    counts = {y: base for y in years}
    for y in rng.choice(years, size=extra, replace=False):
        counts[y] += 1
    return counts


def years_available(side: str, lo: int, hi: int) -> list[int]:
    return [y for y in range(lo, hi + 1)
            if os.path.exists(SOURCES[side]["draw"].format(year=y))]


def _check_paper_parity(year: int) -> None:
    """The id-bearing paper file must be the training file, not a re-extract of it."""
    a = pq.ParquetFile(SOURCES["paper"]["train"].format(year=year)).metadata.num_rows
    b = pq.ParquetFile(SOURCES["paper"]["draw"].format(year=year)).metadata.num_rows
    assert a == b, (f"{year}: training file has {a:,} rows, the id-bearing file {b:,}. "
                    f"They are not the same corpus, so a sampled openalex_id cannot be "
                    f"assumed to name a document the chain trained on.")


def draw_papers(rng, need_by_year: dict[int, int], exclude: frozenset) -> pd.DataFrame:
    """One row group per year chosen at random, then a uniform reservoir draw inside it.

    Two things this avoids. Sampling the first N rows of a year file samples however that file
    happens to be ordered, not the year. And materialising a row group costs over a GB in these
    columns, so a reservoir over streamed batches keeps the peak at one batch.

    Reservoir sampling (Algorithm R) over the row group's batches is exactly uniform over that
    row group; row groups are equal-sized except the last, so choosing one uniformly makes the
    whole thing a two-stage sample with no order bias.
    """
    out = []
    for y, need in sorted(need_by_year.items()):
        if need == 0:
            continue
        _check_paper_parity(y)
        pf = pq.ParquetFile(SOURCES["paper"]["draw"].format(year=y))
        gi = int(rng.integers(0, pf.metadata.num_row_groups))
        keep, seen = [], 0
        for batch in pf.iter_batches(batch_size=20_000, row_groups=[gi],
                                     columns=["openalex_id", "abstract",
                                              "publication_date"]):
            d = batch.to_pandas()
            # The trainer (train_chain.load_paper_year) keeps only rows whose publication_date year
            # equals the file's year, and drops null abstracts. The same filter is applied here, so
            # that a sampled document is one the chain was trained on.
            yr = pd.to_datetime(d["publication_date"], errors="coerce").dt.year
            d = d[(yr == y) & d["abstract"].map(ok_text) & d["openalex_id"].notna()
                  & ~d["openalex_id"].astype(str).isin(exclude)]
            for oid, abst in zip(d["openalex_id"].values, d["abstract"].values):
                seen += 1
                if len(keep) < need:
                    keep.append((oid, abst))
                else:
                    j = int(rng.integers(0, seen))          # Algorithm R
                    if j < need:
                        keep[j] = (oid, abst)
            del d, batch
        del pf; gc.collect()
        if len(keep) < need:
            print(f"  [warn] paper {y}: wanted {need}, the row group yielded {len(keep)}")
        if keep:
            out.append(pd.DataFrame(keep, columns=["work_id", "abstract"]).assign(year=y))
    cols = ["work_id", "abstract", "year"]
    return (pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols))[cols]


def draw_patents(rng, need_by_year: dict[int, int], exclude: frozenset,
                 side: str = "patent_grant") -> pd.DataFrame:
    """A whole patent cohort is 16-80 MB in these two columns, so the uniform draw over the
    full file is affordable -- no row-group stage needed. `year` in the file IS the cohort
    year (grant year in the grant corpus, filing year in the filing corpus) and IS the training
    cohort of the chains that side is scored with."""
    out = []
    for y, need in sorted(need_by_year.items()):
        if need == 0:
            continue
        d = pq.read_table(SOURCES[side]["draw"].format(year=y),
                          columns=["patent_id", "abstract"]).to_pandas()
        d = d[d["abstract"].map(ok_text) & d["patent_id"].notna()
              & ~d["patent_id"].astype(str).isin(exclude)]
        take = min(need, len(d))
        if take < need:
            print(f"  [warn] patent {y}: wanted {need}, the cohort yielded {take}")
        g = d.iloc[rng.choice(len(d), size=take, replace=False)][["patent_id", "abstract"]]
        out.append(g.assign(year=y))
        del d; gc.collect()
    cols = ["patent_id", "abstract", "year"]
    df = (pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols))[cols]
    df["patent_id"] = df["patent_id"].astype(str)
    return df


DRAW = {"paper":         draw_papers,
        "patent_grant":  lambda rng, need, excl: draw_patents(rng, need, excl, "patent_grant"),
        "patent_filing": lambda rng, need, excl: draw_patents(rng, need, excl, "patent_filing")}


def lookup_patent_meta(ids: set[str]) -> dict[str, tuple[int, int]]:
    """{patent_id: (filing_year, grant_year)} for `ids`, streamed a batch at a time.

    The table has one row per patent; only the sampled ids are wanted, so the scan is filtered
    batch by batch and nothing else is kept."""
    out: dict[str, tuple[int, int]] = {}
    pf = pq.ParquetFile(PAT_META)
    for batch in pf.iter_batches(batch_size=200_000,
                                 columns=["patent_id", "filing_year", "grant_year"]):
        pid = batch.column("patent_id").to_pylist()
        fy = batch.column("filing_year").to_pylist()
        gy = batch.column("grant_year").to_pylist()
        for a, b, c in zip(pid, fy, gy):
            a = str(a)
            if a in ids and a not in out and b is not None and c is not None:
                out[a] = (int(b), int(c))
        del batch, pid, fy, gy
        if len(out) == len(ids):
            break
    gc.collect()
    return out


def extend(side: str, n: int, lo: int, hi: int, seed: int) -> tuple[pd.DataFrame, int]:
    """Grow this side's sample to n, KEEPING every document already in the CSV."""
    idc = SOURCES[side]["out_id"]
    have_df = pd.read_csv(OUT_CSV[side], dtype={idc: str}) if os.path.exists(OUT_CSV[side]) \
        else pd.DataFrame(columns=[idc, "abstract", "year"])
    years = years_available(side, lo, hi)
    if not years:
        sys.exit(f"[ERROR] no {side} corpus files in {lo}-{hi} under "
                 f"{os.path.dirname(SOURCES[side]['draw'])}")
    if len(have_df) >= n:
        print(f"  {side:<14} already holds {len(have_df)} (target {n}) — nothing to draw")
        return have_df, 0
    want = pick_per_year(n, years, side_rng(seed, side, "quota"))
    rng = side_rng(seed, side, "draw")
    have = have_df.groupby("year").size().to_dict() if len(have_df) else {}
    need = {y: max(0, want[y] - have.get(y, 0)) for y in years}
    if sum(need.values()) == 0:
        print(f"  {side:<14} already holds {len(have_df)} — nothing to draw")
        return have_df, 0
    print(f"  {side:<14} holds {len(have_df)}, drawing {sum(need.values())} more "
          f"(target {n} over {len(years)} cohort years)")
    fresh = DRAW[side](rng, need, frozenset(have_df[idc].astype(str)))
    return pd.concat([have_df, fresh], ignore_index=True), len(fresh)


def check(n_target: int | None = None) -> int:
    """Re-verify every sampled id against the training corpus it claims to come from."""
    bad = 0
    for side in SIDES:
        if not os.path.exists(OUT_CSV[side]):
            print(f"  {side:<14} MISSING -> {OUT_CSV[side]}")
            bad += 1
            continue
        idc = SOURCES[side]["out_id"]
        src = SOURCES[side]["id"]
        df = pd.read_csv(OUT_CSV[side], dtype={idc: str})
        miss = 0
        for y, g in df.groupby("year"):
            p = SOURCES[side]["draw"].format(year=int(y))
            if not os.path.exists(p):
                miss += len(g); continue
            ids = set(pq.read_table(p, columns=[src]).column(src).to_pylist())
            ids = {str(i) for i in ids}
            miss += sum(1 for i in g[idc].astype(str) if i not in ids)
            del ids; gc.collect()
        if side == "paper":
            for y in df["year"].unique():
                _check_paper_parity(int(y))
        status = "OK" if miss == 0 else f"{miss} NOT IN THE TRAINING COHORT"
        print(f"  {side:<14} {len(df):>5} rows, cohorts {df.year.min()}-{df.year.max()}, "
              f"{df.year.nunique()} distinct, ids checked against the corpus: {status}")
        bad += miss
        if n_target is not None and len(df) != n_target:
            print(f"          [warn] {len(df)} rows against a target of {n_target}")
            bad += 1
    # The two patent samples are drawn independently, so some patents may sit in both. That
    # is harmless -- shards are keyed by (model, doc_id) and the two families never share a
    # model -- but it is worth knowing when reading a per-document comparison.
    if all(os.path.exists(OUT_CSV[s]) for s in PAT_SIDES):
        ids = [set(pd.read_csv(OUT_CSV[s], dtype={"patent_id": str})["patent_id"])
               for s in PAT_SIDES]
        print(f"  patents in both the grant and the filing sample: {len(ids[0] & ids[1])}")
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=int(os.environ.get("NB_SAMPLE_N", DEFAULT_N)),
                    help=f"documents per side (default {DEFAULT_N}); raising it extends the "
                         "CSVs, lowering it changes nothing")
    ap.add_argument("--cohort-from", type=int,
                    default=int(os.environ.get("NB_COHORT_FROM", "1980")))
    ap.add_argument("--cohort-to", type=int,
                    default=int(os.environ.get("NB_COHORT_TO", "2020")))
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--sides", nargs="+", choices=SIDES, default=list(SIDES),
                    help="the sides to draw (default: all three)")
    ap.add_argument("--check", action="store_true",
                    help="verify the existing CSVs, draw nothing")
    a = ap.parse_args()

    if a.check:
        print("checking the sample against the training corpora")
        return check(a.n)

    assert a.cohort_from <= a.cohort_to, "empty cohort window"
    os.makedirs(OUT_DIR, exist_ok=True)
    print(f"target {a.n}/side, cohorts {a.cohort_from}-{a.cohort_to}, seed {a.seed}")
    print("sources (what the chains trained on):")
    for s in a.sides:
        print(f"  {s:<14} {SOURCES[s]['clock']:<7} {SOURCES[s]['draw']}")

    written = {}
    for side in a.sides:
        df, n_new = extend(side, a.n, a.cohort_from, a.cohort_to, a.seed)
        idc = SOURCES[side]["out_id"]
        assert df[idc].astype(str).is_unique, f"duplicate {idc} in the {side} sample"
        df = df.sort_values(["year", idc]).reset_index(drop=True)
        df[[idc, "abstract", "year"]].to_csv(OUT_CSV[side], index=False)
        written[side] = dict(rows=len(df), added=n_new, clock=SOURCES[side]["clock"],
                             path=OUT_CSV[side])
        vc = df["year"].value_counts()
        print(f"  -> {OUT_CSV[side]}  ({len(df)} rows, {df.year.nunique()} cohorts, "
              f"{vc.min()}-{vc.max()} per cohort)")

    # Each patent CSV carries ITS training clock in `year`. The other clock, which the analysis
    # also uses, is joined at scoring time from patentsview.metadata_all, not sampled: checked
    # here, so that the join is known to resolve before a GPU job depends on it.
    pats = {s: pd.read_csv(OUT_CSV[s], dtype={"patent_id": str}) for s in PAT_SIDES if s in a.sides}
    if not pats:
        return 0
    found = lookup_patent_meta(set().union(*(set(p["patent_id"].astype(str))
                                              for p in pats.values())))
    meta_idx = {"filing": 0, "grant": 1}
    print()
    for s, p in pats.items():
        clk = SOURCES[s]["clock"]
        ids = p["patent_id"].astype(str)
        n_miss = sum(1 for i in ids if i not in found)
        agree = sum(1 for i, y in zip(ids, p["year"])
                    if i in found and found[i][meta_idx[clk]] == y)
        print(f"{s:<14} metadata join: {len(p) - n_miss}/{len(p)} matched, "
              f"{clk}_year agrees with the cohort year on {agree}/{len(p) - n_miss}")
        if n_miss:
            print(f"  [warn] {n_miss} sampled patents are absent from "
                  f"{os.path.basename(PAT_META)} — the other clock cannot be drawn for those")
        written[s]["meta_matched"] = len(p) - n_miss
        written[s]["meta_clock_agrees"] = agree

    json.dump({"built": datetime.datetime.now().isoformat(timespec="seconds"),
               "n_per_side": a.n, "cohort_from": a.cohort_from, "cohort_to": a.cohort_to,
               "seed": a.seed, "min_words": MIN_WORDS,
               "sides": {s: dict(clock=SOURCES[s]["clock"], source=SOURCES[s]["draw"])
                         for s in a.sides},
               "clock_source": "src/scitech/chains.py: grant year for Pat_BERT and Pat_PatBERT, "
                               "filing year for Pat_BERT_filing and Pat_PatBERT_filing",
               "written": written},
              open(PROVENANCE, "w"), indent=2)
    print(f"provenance -> {PROVENANCE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
