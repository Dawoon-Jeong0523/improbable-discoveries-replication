#!/usr/bin/env python3
"""Build the OpenAlex paper training corpus: one parquet per publication year, and an id-bearing copy for scoring.

Stage 1 (extract)      every shard of the OpenAlex works dump -> rows with language == "en" and publication_year >= 1970
                       whose abstract can be reconstructed from abstract_inverted_index -> a dataset partitioned by
                       publication_year (training_corpora.paper_partitioned/publication_year=<year>/).
Stage 2 (consolidate)  each year partition -> work_<year>.parquet (training_corpora.paper_by_year). These are the files
                       the paper chains train on (train_chain.py reads publication_date and abstract).
Stage 3 (attach-ids)   the dump's work id (W...) is attached by normalized title + publication_year; titles that map to
                       more than one id within a year are dropped from the map, so their rows keep a null id. Output:
                       training_corpora.paper_by_year_with_id/work_<year>.parquet (same rows plus openalex_id), the
                       corpus the paper scorer reads, and openalex_id_map.parquet / openalex_id_attach_coverage.csv next
                       to the yearly files.

No document-type filter is applied. Titles are carried but never used as model input.

    python src/training/build_paper_corpus.py extract
    python src/training/build_paper_corpus.py consolidate
    python src/training/build_paper_corpus.py attach-ids
    python src/training/build_paper_corpus.py all

Inputs: training_corpora.openalex_works_dump (directory of the dump's parquet shards, with id, title, language,
publication_year, publication_date, abstract_inverted_index, type, ...). Existing outputs are skipped, never replaced.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.config import external  # noqa: E402

MIN_YEAR = 1970
BATCH = 250_000

READ_COLS = [
    "abstract_inverted_index",
    "language",
    "publication_year",
    "title",
    "display_name",
    "concepts",
    "concepts_count",
    "authors_count",
    "grants",
    "mesh",
    "open_access",
    "publication_date",
    "referenced_works_count",
    "type",
]

KEEP_COLS = [
    "title",
    "display_name",
    "abstract",
    "concepts",
    "concepts_count",
    "authors_count",
    "grants",
    "mesh",
    "open_access",
    "publication_date",
    "publication_year",
    "referenced_works_count",
    "type",
]


def reconstruct_abstract(inv_index) -> str | None:
    """Reconstruct an OpenAlex abstract from its inverted index; None when it cannot be rebuilt."""
    if inv_index is None or (isinstance(inv_index, float) and pd.isna(inv_index)):
        return None

    if isinstance(inv_index, str):
        inv_index = inv_index.strip()
        if inv_index == "" or inv_index.lower() == "null":
            return None
        try:
            inv_index = json.loads(inv_index)
        except Exception:
            return None

    if not isinstance(inv_index, dict) or len(inv_index) == 0:
        return None

    try:
        max_pos = max(p for positions in inv_index.values() for p in positions)
    except Exception:
        return None

    words = [""] * (max_pos + 1)
    for w, positions in inv_index.items():
        if not isinstance(positions, (list, tuple)):
            continue
        for p in positions:
            if isinstance(p, int) and 0 <= p <= max_pos:
                words[p] = w

    abstract = " ".join(words).strip()
    return abstract if abstract else None


def extract(dump_dir: str, out_dir: str) -> None:
    """Stage 1: shard -> filter (English, year >= 1970) -> reconstruct -> drop missing -> partitioned dataset."""
    os.makedirs(out_dir, exist_ok=True)
    file_list = sorted([f for f in os.listdir(dump_dir) if f.endswith(".parquet")])
    t0 = time.time()
    for i, file in enumerate(file_list):
        temp_df = pd.read_parquet(os.path.join(dump_dir, file), columns=READ_COLS)
        temp_df["publication_year"] = pd.to_numeric(temp_df["publication_year"], errors="coerce")
        temp_df = temp_df[(temp_df["language"] == "en") & (temp_df["publication_year"] >= MIN_YEAR)]
        if len(temp_df) == 0:
            continue
        temp_df["abstract"] = temp_df["abstract_inverted_index"].apply(reconstruct_abstract)
        temp_df = temp_df[temp_df["abstract"].notna()]
        if len(temp_df) == 0:
            continue
        temp_df = temp_df[KEEP_COLS]
        table = pa.Table.from_pandas(temp_df, preserve_index=False)
        pq.write_to_dataset(
            table,
            root_path=out_dir,
            partition_cols=["publication_year"],
            existing_data_behavior="overwrite_or_ignore",
            compression="snappy",
        )
        if (i + 1) % 20 == 0:
            print(f"  [{time.time() - t0:.0f}s] {i + 1}/{len(file_list)} shards", flush=True)
    print(f"extract: {len(file_list)} shards -> {out_dir}")


def consolidate(part_dir: str, out_dir: str) -> None:
    """Stage 2: each publication_year=<year> partition -> one work_<year>.parquet."""
    os.makedirs(out_dir, exist_ok=True)
    pattern = re.compile(r"^publication_year=(\d{4})$")
    year_dirs = sorted((int(m.group(1)), os.path.join(part_dir, name))
                       for name in os.listdir(part_dir) if (m := pattern.match(name)))
    if not year_dirs:
        raise RuntimeError(f"No year partitions found under: {part_dir}")
    for year, ydir in year_dirs:
        out_path = os.path.join(out_dir, f"work_{year}.parquet")
        if os.path.exists(out_path):
            continue
        table = ds.dataset(ydir, format="parquet").to_table()
        pq.write_table(table, out_path, compression="snappy")
        if (not os.path.exists(out_path)) or (os.path.getsize(out_path) == 0):
            raise RuntimeError(f"Parquet write failed or empty: {out_path}")
        print(f"  work_{year}.parquet  {table.num_rows:>10,}")


def norm_title(s: pd.Series) -> pd.Series:
    """Vectorized title normalization (lowercase, alnum-only, collapse spaces)."""
    return (s.fillna("").astype(str).str.lower()
             .str.replace(r"[^a-z0-9]+", " ", regex=True).str.strip())


def attach_ids(dump_dir: str, work_dir: str, out_dir: str) -> None:
    """Stage 3: (normalized title, publication_year) -> work id map from the dump, then a left join per year."""
    os.makedirs(out_dir, exist_ok=True)
    map_path = os.path.join(work_dir, "openalex_id_map.parquet")
    if os.path.exists(map_path):
        print(f"Map already exists: {map_path} (delete to rebuild)")
    else:
        t0 = time.time()
        scanner = ds.dataset(dump_dir).scanner(
            columns=["id", "title", "publication_year", "language"], batch_size=BATCH)
        writer = None
        n_in = n_out = 0
        for i, batch in enumerate(scanner.to_batches()):
            df = batch.to_pandas()
            n_in += len(df)
            yr = pd.to_numeric(df["publication_year"], errors="coerce")
            df = df[(df["language"] == "en") & (yr >= MIN_YEAR)]
            if df.empty:
                continue
            out = pd.DataFrame({
                "title_norm": norm_title(df["title"]),
                "year": pd.to_numeric(df["publication_year"], errors="coerce").astype("Int64"),
                "openalex_id": df["id"].astype(str).str.rstrip("/").str.rsplit("/", n=1).str[-1],
            })
            out = out[(out["title_norm"] != "") & out["year"].notna()]
            if out.empty:
                continue
            tbl = pa.Table.from_pandas(out, preserve_index=False)
            if writer is None:
                writer = pq.ParquetWriter(map_path, tbl.schema)
            writer.write_table(tbl)
            n_out += len(out)
            if (i + 1) % 50 == 0:
                print(f"  batch {i + 1}: scanned {n_in:,} -> kept {n_out:,}  ({time.time() - t0:.0f}s)")
        if writer:
            writer.close()
        print(f"map: scanned {n_in:,}, wrote {n_out:,} id rows -> {map_path} in {time.time() - t0:.0f}s")

    map_ds = ds.dataset(map_path)
    rows = []
    for year in range(MIN_YEAR, 2026):
        wf = os.path.join(work_dir, f"work_{year}.parquet")
        of = os.path.join(out_dir, f"work_{year}.parquet")
        if not os.path.exists(wf) or os.path.exists(of):
            continue
        w = pd.read_parquet(wf)
        w["title_norm"] = norm_title(w["title"])
        # this year's id map; titles that map to more than one id are dropped (ambiguous)
        mp = map_ds.to_table(filter=ds.field("year") == year).to_pandas()
        mp = mp.drop_duplicates("title_norm", keep=False)[["title_norm", "openalex_id"]]
        w = w.merge(mp, on="title_norm", how="left").drop(columns=["title_norm"])
        cov = w["openalex_id"].notna().mean()
        w.to_parquet(of, index=False)
        rows.append({"year": year, "n": len(w), "id_coverage": round(float(cov), 3),
                     "ambiguous_dropped": "title-level"})
        print(f"  {year}: n={len(w):,}  id coverage={cov:.1%}")
    if rows:
        pd.DataFrame(rows).to_csv(os.path.join(work_dir, "openalex_id_attach_coverage.csv"), index=False)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=["extract", "consolidate", "attach-ids", "all"])
    a = ap.parse_args()
    dump = str(external("training_corpora.openalex_works_dump"))
    part = str(external("training_corpora.paper_partitioned", must_exist=False))
    work = str(external("training_corpora.paper_by_year", must_exist=False))
    with_id = str(external("training_corpora.paper_by_year_with_id", must_exist=False))
    if a.stage in ("extract", "all"):
        print(f"dump: {len(glob.glob(os.path.join(dump, '*.parquet')))} shards in {dump}")
        extract(dump, part)
    if a.stage in ("consolidate", "all"):
        consolidate(part, work)
    if a.stage in ("attach-ids", "all"):
        attach_ids(dump, work, with_id)
    return 0


if __name__ == "__main__":
    sys.exit(main())
