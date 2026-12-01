#!/usr/bin/env python3
"""Build the patent training corpora from PatentsView: one parquet per year, under the filing and the grant clock.

Population: utility patents (explicit filter on g_patent.patent_type) with a non-empty abstract. The two clocks are
built from ONE utility-patent id set, so the two corpora hold the same patents and differ only in how they are
cohorted:

    filing  year of g_application.filing_date (the manuscript's patent chain, Pat_BERT_filing). Recent filing cohorts
            hold only the patents already granted when the PatentsView release was cut, so cohorts after about 2020 are
            incomplete (right-censored), not small.
    grant   year of g_patent.patent_date (the grant-year robustness chains).

Each file holds the columns [patent_id, abstract, year] (zstd), year = the clock's year, abstracts stripped and
lower-cased; patent ids are de-duplicated within a year; years 1976-2025.

    python src/training/build_patent_corpus.py --plan             # what exists, what is missing
    python src/training/build_patent_corpus.py --clock filing     # build (skips a clock already written)
    python src/training/build_patent_corpus.py --force            # rebuild both clocks

Inputs: patentsview.granted_raw (g_patent_abstract.tsv.zip, g_patent.tsv.zip, g_application.tsv.zip).
Outputs: training_corpora.patent_filing_year and training_corpora.patent_grant_year (patents_<year>.parquet).
"""
from __future__ import annotations

import argparse
import gc
import os
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.config import external  # noqa: E402


def pv(name: str) -> str:
    return os.path.join(str(external("patentsview.granted_raw")), name)


ABS_ZIP = "g_patent_abstract.tsv.zip"      # patent_id, patent_abstract
PAT_ZIP = "g_patent.tsv.zip"               # patent_id, patent_type, patent_date
APP_ZIP = "g_application.tsv.zip"          # patent_id, filing_date


def clock_dir(clock: str) -> str:
    return str(external({"grant": "training_corpora.patent_grant_year",
                         "filing": "training_corpora.patent_filing_year"}[clock], must_exist=False))


YEAR_MIN, YEAR_MAX = 1976, 2025
PATENT_TYPES = ("utility",)      # explicit; design patents have no abstract, but that must not be relied on
LOWERCASE = True
COMPRESSION = "zstd"
CHUNK = 500_000


def utility_ids():
    """The set of utility patent ids, and their grant years, from g_patent.tsv.zip."""
    t0 = time.time()
    z = zipfile.ZipFile(pv(PAT_ZIP))
    gy = {}
    n_seen = 0
    counts = {}
    with z.open(z.namelist()[0]) as fh:
        for ch in pd.read_csv(fh, sep="\t", quotechar='"', dtype=str,
                              usecols=["patent_id", "patent_type", "patent_date"],
                              chunksize=CHUNK, on_bad_lines="skip"):
            n_seen += len(ch)
            for t, c in ch["patent_type"].value_counts().items():
                counts[t] = counts.get(t, 0) + int(c)
            ch = ch[ch["patent_type"].isin(PATENT_TYPES)]
            y = pd.to_datetime(ch["patent_date"], errors="coerce").dt.year
            m = y.between(YEAR_MIN, YEAR_MAX)
            gy.update(zip(ch.loc[m, "patent_id"].astype(str), y[m].astype(int)))
            del ch, y, m
            gc.collect()
    print(f"[{time.time()-t0:.0f}s] g_patent: {n_seen:,} rows scanned")
    for t, c in sorted(counts.items(), key=lambda kv: -kv[1]):
        mark = "  <- kept" if t in PATENT_TYPES else ""
        print(f"    {str(t):<34}{c:>10,}{mark}")
    print(f"  -> {len(gy):,} {'/'.join(PATENT_TYPES)} patents granted {YEAR_MIN}-{YEAR_MAX}")
    return gy


def filing_year_map(util):
    """patent_id -> filing year, for the utility ids, from g_application.tsv.zip.

    Restricted to `util` so the two corpora hold the same patents under two clocks."""
    t0 = time.time()
    z = zipfile.ZipFile(pv(APP_ZIP))
    keep = {}
    n_seen = n_bad = 0
    with z.open(z.namelist()[0]) as fh:
        for ch in pd.read_csv(fh, sep="\t", quotechar='"', dtype=str,
                              usecols=["patent_id", "filing_date"],
                              chunksize=CHUNK, on_bad_lines="skip"):
            n_seen += len(ch)
            ch["patent_id"] = ch["patent_id"].astype(str)
            ch = ch[ch["patent_id"].isin(util)]
            y = pd.to_datetime(ch["filing_date"], errors="coerce").dt.year
            m = y.between(YEAR_MIN, YEAR_MAX)      # also drops implausible years (typos)
            n_bad += int((~m).sum())
            keep.update(zip(ch.loc[m, "patent_id"], y[m].astype(int)))
            del ch, y, m
            gc.collect()
    print(f"[{time.time()-t0:.0f}s] g_application: {n_seen:,} rows, "
          f"{len(keep):,} utility patents with a filing year in {YEAR_MIN}-{YEAR_MAX} "
          f"({n_bad:,} out of range or unparseable)")
    return keep


def year_map(clock):
    util = utility_ids()
    if clock == "grant":
        return util
    return filing_year_map(set(util))


def build(clock, force: bool = False):
    OUT_DIR = clock_dir(clock)
    os.makedirs(OUT_DIR, exist_ok=True)
    have = {int(f[8:12]) for f in os.listdir(OUT_DIR) if f.startswith("patents_")}
    if have and not force:
        print(f"{len(have)} year files already present ({min(have)}-{max(have)}); --force to rebuild")
        return

    print(f"\n### building the {clock}-year corpus -> {OUT_DIR}\n")
    id2year = year_map(clock)

    t0 = time.time()
    buf = {}
    n_seen = n_kept = n_empty = n_notype = 0
    z = zipfile.ZipFile(pv(ABS_ZIP))
    with z.open(z.namelist()[0]) as fh:
        for i, ch in enumerate(pd.read_csv(fh, sep="\t", quotechar='"', dtype=str,
                                           chunksize=CHUNK, on_bad_lines="skip")):
            n_seen += len(ch)
            ch = ch.rename(columns={"patent_abstract": "abstract"})
            ch["patent_id"] = ch["patent_id"].astype(str)
            ch["year"] = ch["patent_id"].map(id2year)
            n_notype += int(ch["year"].isna().sum())
            ch = ch.dropna(subset=["year", "abstract"])
            if len(ch):
                ch["year"] = ch["year"].astype(int)
                ch["abstract"] = ch["abstract"].astype(str).str.strip()
                if LOWERCASE:
                    ch["abstract"] = ch["abstract"].str.lower()
                empty = ch["abstract"] == ""
                n_empty += int(empty.sum())
                ch = ch[~empty]
                for y, g in ch.groupby("year", sort=False):
                    buf.setdefault(y, []).append(g[["patent_id", "abstract", "year"]])
                    n_kept += len(g)
            del ch
            if (i + 1) % 4 == 0:
                print(f"  [{time.time()-t0:.0f}s] {n_seen:,} scanned, {n_kept:,} kept", flush=True)
            gc.collect()

    print(f"\n[{time.time()-t0:.0f}s] writing {len(buf)} year files -> {OUT_DIR}")
    total = 0
    for y in sorted(buf):
        df = pd.concat(buf[y], ignore_index=True).drop_duplicates("patent_id")
        df.to_parquet(f"{OUT_DIR}/patents_{y}.parquet", index=False, compression=COMPRESSION)
        total += len(df)
        print(f"  patents_{y}.parquet  {len(df):>9,}")
    print(f"\nscanned {n_seen:,} abstract rows")
    print(f"  dropped, not a kept type or out of year range : {n_notype:,}")
    print(f"  dropped, empty abstract                       : {n_empty:,}")
    print(f"  written                                       : {total:,}")


def plan(clock):
    OUT_DIR = clock_dir(clock)
    print(f"\ncorpus dir : {OUT_DIR}   [{clock} year]")
    if not os.path.isdir(OUT_DIR):
        print("  not built")
        return
    rows = []
    for f in sorted(os.listdir(OUT_DIR)):
        if not f.endswith(".parquet"):
            continue
        p = f"{OUT_DIR}/{f}"
        rows.append((int(f[8:12]), pq.ParquetFile(p).metadata.num_rows, os.path.getsize(p)))
    if not rows:
        print("  empty")
        return
    tot = sum(r[1] for r in rows)
    print(f"  {len(rows)} years {rows[0][0]}-{rows[-1][0]}, {tot:,} patents, "
          f"{sum(r[2] for r in rows)/1e9:.2f} GB")
    print(f"  schema: {pq.ParquetFile(f'{OUT_DIR}/patents_{rows[0][0]}.parquet').schema_arrow.names}")
    if clock == "filing":
        print("  NOTE: filing cohorts after ~2020 are censored: only the patents already")
        print("        granted by the PatentsView release are present.")
    print(f"  {'year':>6}{'count':>11}")
    for y, n, _ in rows:
        if y in (1976, 1990, 2000, 2010, 2018, 2020, 2021, 2022, 2023, 2024, 2025):
            print(f"  {y:>6}{n:>11,}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--clock", default="both", choices=["grant", "filing", "both"])
    a = ap.parse_args()
    clocks = ["grant", "filing"] if a.clock == "both" else [a.clock]
    for c in clocks:
        if a.plan:
            plan(c)
        else:
            build(c, force=a.force)
            plan(c)
