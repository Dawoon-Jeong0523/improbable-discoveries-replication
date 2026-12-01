#!/usr/bin/env python3
"""PPPL of every paper in the OpenAlex training corpus, one publication-year cohort at a time, split into fixed-size
chunks so that a chunk is one array task and a year is a folder of chunks (all tokens, sliding windows).

    python src/scoring/score_paper_corpus.py --plan --from 2015 --to 2020           # done / to do / GPU time
    python src/scoring/score_paper_corpus.py --model OA_BERT --year 2018 --chunk 7  # one array task
    python src/scoring/score_paper_corpus.py --consolidate --model OA_BERT --year 2018   # chunks -> one parquet (CPU)
    python src/scoring/score_paper_corpus.py --build-manifest                       # a new manifest (new corpus only)

DOCUMENT SET. training_corpora.paper_by_year_with_id/work_<year>.parquet: the yearly training files with the OpenAlex
work id attached (doc_id = openalex_id, W...), filtered as the training loader filters them (publication year of
publication_date equal to the file's year, non-null abstract), plus a non-null openalex_id and >= 10 whitespace
words. Rows whose title matched no unique work id carry no id and are not scored.

CHUNKS. chunk = blake2b(f"{year}:{openalex_id}", 8 bytes) mod n_chunks: a pure function of the id. n_chunks per year is
pinned in chunks.json (100,000 documents per chunk for the production run; NB_MANIFEST names another file). Changing
n_chunks re-shuffles every document into a different chunk and orphans the parts already on disk.

RESUMABLE. Parts are flushed every NB_FLUSH_EVERY (1,000) documents into <out>/_parts/<model>_paper_<year>/chunk_<k>/;
a restarted task skips the ids already flushed. A finished chunk leaves chunk_<k>.done. --consolidate merges a year's
chunks into <out>/<model>/paper_<year>.parquet once every chunk has its marker.

MODEL. OA_BERT (default) or OA_SciBERT. MODEL_LAG=1: cohort t is scored by checkpoint t-1, loaded with
allow_previous=False. Output root: <scores.root>/PaperCorpusAll (NB_OUT_ROOT overrides); NB_MODEL_LAG=0 writes the
in-sample variant to PaperCorpusAll_insample. NB_YEAR_MIN / NB_YEAR_MAX bound the cohorts a new manifest covers
(1980-2020 for the production run).
"""
import argparse
import datetime
import gc
import glob
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.chains import chain_dir  # noqa: E402
from scitech.config import external  # noqa: E402
from scoring import kernel as K  # noqa: E402

HERE = Path(__file__).resolve().parent
MANIFEST = os.environ.get("NB_MANIFEST") or str(HERE / "chunks.json")
CHUNK_DOCS = int(os.environ.get("NB_CHUNK_DOCS", "100000"))   # only read by --build-manifest


def corpus_dir() -> str:
    return str(external("training_corpora.paper_by_year_with_id"))


MODEL_DIR = {m: str(chain_dir(m)) for m in ("OA_BERT", "OA_SciBERT")}
MODELS = list(MODEL_DIR)

MODEL_LAG = int(os.environ.get("NB_MODEL_LAG", "1"))   # 1 = pre-event, 0 = in-sample
assert MODEL_LAG in (0, 1), f"NB_MODEL_LAG must be 0 or 1, got {MODEL_LAG}"
# Documents per part file; a killed task loses at most the documents since the last flush
FLUSH_EVERY = int(os.environ.get("NB_FLUSH_EVERY", "1000"))
YEAR_MIN = int(os.environ.get("NB_YEAR_MIN", "1980"))
YEAR_MAX = int(os.environ.get("NB_YEAR_MAX", "2020"))

_TAG = "PaperCorpusAll" if MODEL_LAG == 1 else "PaperCorpusAll_insample"
OUT_ROOT = os.environ.get("NB_OUT_ROOT") or os.path.join(str(external("scores.root", must_exist=False)), _TAG)

# Throughput at which --plan costs the work, in masked tokens per second (one forward per token); the two figures are
# those of the GPUs of the production cluster and only scale the plan's estimate
TOK_PER_S_H200 = 910.0
TOK_PER_S_H100 = 150.0


# ── Manifest: n_chunks per year, pinned once ─────────────────────────────────────────────────────────────────────
def load_manifest(required=True):
    if not os.path.exists(MANIFEST):
        if required:
            raise SystemExit(f"[ERROR] {MANIFEST} not found; run: python score_paper_corpus.py --build-manifest")
        return None
    return json.load(open(MANIFEST))


def build_manifest(force=False):
    """Count the usable documents of every year (the scorer's own filter) and pin n_chunks = ceil(usable / CHUNK_DOCS)."""
    if os.path.exists(MANIFEST) and not force:
        raise SystemExit(f"[ERROR] {MANIFEST} exists. Changing n_chunks re-shuffles every document into a different "
                         f"chunk and orphans the parts on disk; pass --force only with an empty {OUT_ROOT}.")
    man = {"built": datetime.datetime.now().isoformat(timespec="seconds"),
           "chunk_docs": CHUNK_DOCS, "corpus": "training_corpora.paper_by_year_with_id (work_<year>.parquet)",
           "usable_from": "load_chunk (publication year == file year, non-null openalex_id, >= 10 words)",
           "hash": "blake2b(f'{year}:{openalex_id}', 8 bytes) mod n_chunks",
           "years": {}}
    for y in range(YEAR_MIN, YEAR_MAX + 1):
        if not os.path.exists(corpus_path(y)):
            continue
        _, n_seen, usable = load_chunk(y, 0, 1)
        man["years"][str(y)] = {"corpus_rows": int(n_seen), "usable": int(usable),
                                "n_chunks": max(1, math.ceil(usable / CHUNK_DOCS))}
    os.makedirs(os.path.dirname(os.path.abspath(MANIFEST)), exist_ok=True)
    json.dump(man, open(MANIFEST, "w"), indent=2)
    n = sum(v["n_chunks"] for v in man["years"].values())
    print(f"manifest -> {MANIFEST}: {len(man['years'])} years, {n} chunks of <= {CHUNK_DOCS:,} docs")
    return man


# ── Documents ────────────────────────────────────────────────────────────────────────────────────────────────────
def corpus_path(year):
    return f"{corpus_dir()}/work_{year}.parquet"


def chunk_of(year, wid, n_chunks):
    h = hashlib.blake2b(f"{year}:{wid}".encode(), digest_size=8).digest()
    return int.from_bytes(h, "big") % n_chunks


def load_chunk(year, k, n_chunks, batch_size=20_000):
    """Every usable document of `year` whose hash lands in chunk k, as (doc_id, abstract); one streaming pass.

    The training loader keeps rows whose publication_date year equals the file's year and drops null abstracts;
    the same filter is applied here, then the non-null id and MIN_WORDS, then the chunk hash."""
    pf = pq.ParquetFile(corpus_path(year))
    ids, texts, n_seen, n_usable = [], [], 0, 0
    for b in pf.iter_batches(batch_size=batch_size, columns=["openalex_id", "abstract", "publication_date"]):
        d = b.to_pandas()
        n_seen += len(d)
        yr = pd.to_datetime(d["publication_date"], errors="coerce").dt.year
        d = d[(yr == year) & d["openalex_id"].notna() & d["abstract"].map(K.ok_text)]
        n_usable += len(d)
        if n_chunks > 1:
            m = d["openalex_id"].astype(str).map(lambda w: chunk_of(year, w, n_chunks) == k)
            d = d[m.values]
        ids.extend(d["openalex_id"].astype(str).tolist())
        texts.extend(d["abstract"].tolist())
        del d, b
    gc.collect()
    docs = pd.DataFrame({"doc_id": ids, "abstract": texts}).drop_duplicates("doc_id")
    docs["year"] = int(year)
    return docs.reset_index(drop=True), n_seen, n_usable


# ── Shards: one directory per (model, year), one sub-directory per chunk ────────────────────────────────────────
def year_dir(model, year):
    return f"{OUT_ROOT}/_parts/{model}_paper_{year}"


def chunk_dir(model, year, k):
    return f"{year_dir(model, year)}/chunk_{k:03d}"


def done_marker(model, year, k):
    return f"{year_dir(model, year)}/chunk_{k:03d}.done"


def final_path(model, year):
    return f"{OUT_ROOT}/{model}/paper_{year}.parquet"


def chunk_is_done(model, year, k):
    return os.path.exists(done_marker(model, year, k))


def _part_rows(path):
    try:
        return pq.ParquetFile(path).metadata.num_rows
    except Exception:
        return 0


def score_chunk(model, year, k, docs, mgr, used, device, batch_mask, bar):
    import torch
    pdir = chunk_dir(model, year, k)
    os.makedirs(pdir, exist_ok=True)
    seen, kk = K.done_ids(pdir)
    if seen:
        print(f"    resuming: {len(seen):,} docs already in {kk} part files")
    rows, n = [], 0
    for r in docs.itertuples(index=False):
        bar.update(1)
        did = str(r.doc_id)
        if did in seen:
            continue
        row = K.score_row(did, r.abstract, year, used, mgr.model, mgr.tokenizer, device, batch_mask)
        if row is None:
            continue
        rows.append(row)
        n += 1
        if n % FLUSH_EVERY == 0:
            kk = K.write_part(rows, pdir, kk, atomic=True)
            rows = []
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    if rows:
        kk = K.write_part(rows, pdir, kk, atomic=True)
    total, _ = K.done_ids(pdir)
    return n, len(total)


def consolidate(model, year, man, force=False):
    """Merge every chunk's parts into one parquet; refuses while a chunk is unfinished unless --force, so a year file
    is either complete or absent."""
    n_chunks = man["years"][str(year)]["n_chunks"]
    missing = [k for k in range(n_chunks) if not chunk_is_done(model, year, k)]
    if missing and not force:
        print(f"  {year}: {len(missing)}/{n_chunks} chunks not finished "
              f"({missing[:8]}{'...' if len(missing) > 8 else ''}): not consolidating")
        return 0
    parts = sorted(glob.glob(f"{year_dir(model, year)}/chunk_*/part_*.parquet"))
    if not parts:
        print(f"  {year}: no parts")
        return 0
    n, _ = K.consolidate_parts(parts, final_path(model, year))
    print(f"  {year}: {len(parts)} parts, {n - man['years'][str(year)]['usable']:+,} rows vs the usable count")
    return n


# ── Plan ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def mean_tokens(model, year):
    """Mean tokens per document of a consolidated year if one exists, else 280 (plan only)."""
    f = final_path(model, year)
    if not os.path.exists(f):
        return 280.0
    return float(pq.read_table(f, columns=["n_tokens"]).column("n_tokens").to_numpy().mean())


def plan(model, lo, hi, gpus=4):
    from scoring.model_manager import get_available_years
    man = load_manifest()
    ck = set(get_available_years(MODEL_DIR[model]))
    print(f"model {model}   lag {MODEL_LAG}")
    print(f"corpus     : {corpus_dir()}/work_<year>.parquet  (filter: pub year == file year, id, >= {K.MIN_WORDS} words)")
    print(f"output     : {OUT_ROOT}")
    print(f"manifest   : {MANIFEST}  (chunks of <= {man['chunk_docs']:,} docs)\n")
    print(f"  {'year':<6}{'usable':>11}{'chunks':>8}{'done':>7}{'todo':>7}{'tok/doc':>9}"
          f"{'todo docs':>12}{'H200 GPU-h':>12}   note")
    tot_docs = tot_tok = 0.0
    tot_chunks = tot_done = 0
    for ys, v in sorted(man["years"].items()):
        y = int(ys)
        if y < lo or y > hi:
            continue
        n_chunks, usable = v["n_chunks"], v["usable"]
        done = sum(chunk_is_done(model, y, k) for k in range(n_chunks))
        todo = n_chunks - done
        mt = mean_tokens(model, y)
        partial_rows = partial_chunks = 0
        for k in range(n_chunks):
            if chunk_is_done(model, y, k):
                continue
            r = sum(_part_rows(pp) for pp in glob.glob(f"{chunk_dir(model, y, k)}/part_*.parquet"))
            if r:
                partial_rows += r
                partial_chunks += 1
        todo_docs = max(0.0, usable * todo / n_chunks - partial_rows)
        todo_tok = todo_docs * mt
        note = f"{partial_chunks} chunks in progress ({partial_rows:,} docs saved)" if partial_rows else ""
        if (y - MODEL_LAG) not in ck:
            note = f"NO CHECKPOINT {y - MODEL_LAG}"
        elif note:
            pass
        elif os.path.exists(final_path(model, y)):
            note = "consolidated"
        elif done == n_chunks:
            note = "all chunks done: consolidate"
        print(f"  {y:<6}{usable:>11,}{n_chunks:>8}{done:>7}{todo:>7}{mt:>9.0f}"
              f"{todo_docs:>12,.0f}{todo_tok / TOK_PER_S_H200 / 3600:>12,.1f}   {note}")
        tot_docs += todo_docs
        tot_tok += todo_tok
        tot_chunks += n_chunks
        tot_done += done
    h200 = tot_tok / TOK_PER_S_H200
    print(f"\n  {tot_docs:,.0f} documents / {tot_tok / 1e9:,.2f} B masked tokens still to score "
          f"in {tot_chunks - tot_done} of {tot_chunks} chunks")
    print(f"  GPU time   : {K.fmt_dur(h200)} on H200  ({h200 / 86400:,.1f} GPU-days)")
    print(f"  wall clock : {K.fmt_dur(h200 / gpus)} with {gpus} GPUs at once, queue wait not included")


def _dropped_allowance(n_docs):
    """Documents that pass MIN_WORDS but tokenise to < MIN_TOKENS are skipped without a row; allow 0.5% before
    calling a chunk incomplete."""
    return int(0.005 * n_docs)


# ── Main ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="OA_BERT", choices=MODELS)
    ap.add_argument("--year", type=int)
    ap.add_argument("--chunk", type=int)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--from", dest="lo", type=int, default=YEAR_MIN)
    ap.add_argument("--to", dest="hi", type=int, default=YEAR_MAX)
    ap.add_argument("--gpus", type=int, default=4)
    ap.add_argument("--build-manifest", action="store_true")
    ap.add_argument("--consolidate", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--list-chunk", action="store_true",
                    help="with --year/--chunk: count the chunk's documents and exit (no GPU)")
    a = ap.parse_args()

    if a.build_manifest:
        build_manifest(force=a.force)
        return 0
    if a.plan:
        plan(a.model, a.lo, a.hi, a.gpus)
        return 0
    man = load_manifest()
    if a.consolidate:
        years = [a.year] if a.year else [int(y) for y in man["years"] if a.lo <= int(y) <= a.hi]
        for y in years:
            consolidate(a.model, y, man, force=a.force)
            if os.path.exists(final_path(a.model, y)):
                K.verify(final_path(a.model, y), f"paper {a.model} {y}")
        return 0
    if a.year is None or a.chunk is None:
        ap.error("--year and --chunk are required (or --plan / --consolidate / --build-manifest)")
    if str(a.year) not in man["years"]:
        ap.error(f"{a.year} is not in {MANIFEST}")
    n_chunks = man["years"][str(a.year)]["n_chunks"]
    if not (0 <= a.chunk < n_chunks):
        ap.error(f"chunk {a.chunk} out of range: {a.year} has {n_chunks} chunks")

    if chunk_is_done(a.model, a.year, a.chunk) and not a.force:
        print(f"{a.year} chunk {a.chunk}: already complete, skipping")
        return 0

    t0 = time.time()
    docs, n_seen, n_usable = load_chunk(a.year, a.chunk, n_chunks)
    print(f"corpus : {corpus_path(a.year)}  {n_seen:,} rows, {n_usable:,} usable, "
          f"chunk {a.chunk}/{n_chunks} holds {len(docs):,}  (scan {K.fmt_dur(time.time() - t0)})")
    if a.list_chunk:
        return 0

    import torch
    from scoring.model_manager import AnnualMLMManager
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    # Masked copies per forward pass follow the card's memory; NB_BATCH_MASK overrides. The score does not depend on it.
    if device.type == "cuda":
        gpu_gb = torch.cuda.get_device_properties(0).total_memory / 2 ** 30
        batch_mask = 256 if gpu_gb >= 40 else 128 if gpu_gb >= 20 else 64
    else:
        gpu_gb, batch_mask = 0, 32
    batch_mask = int(os.environ.get("NB_BATCH_MASK", batch_mask))
    print(f"device : {device}"
          f"{' - ' + torch.cuda.get_device_name(0) + f' ({gpu_gb:.0f} GB), batch_mask {batch_mask}' if device.type == 'cuda' else ''}")
    print(f"cohort : paper {a.year} chunk {a.chunk}  ->  {a.model} @ {a.year - MODEL_LAG}")
    print(f"output : {chunk_dir(a.model, a.year, a.chunk)}")

    mgr = AnnualMLMManager(MODEL_DIR[a.model], device, a.model)
    want = a.year - MODEL_LAG
    used = mgr.load_year(want, allow_previous=False)
    assert used is not None, f"checkpoint {want} does not exist in {MODEL_DIR[a.model]}: cohort not scoreable yet"
    assert used == want, f"asked {want}, got {used}"
    mgr.model.eval()

    from tqdm.auto import tqdm
    t1 = time.time()
    bar = tqdm(total=len(docs), unit="doc", desc=f"paper {a.year}#{a.chunk}", smoothing=0.02, dynamic_ncols=True)
    n_new, n_total = score_chunk(a.model, a.year, a.chunk, docs, mgr, used, device, batch_mask, bar)
    bar.close()
    mgr.unload()
    dt = time.time() - t1
    print(f"  scored {n_new:,} new in {K.fmt_dur(dt)} ({dt / max(1, n_new):.3f} s/doc); "
          f"chunk holds {n_total:,} of {len(docs):,}")
    # Complete when every usable document of the chunk is in a part (up to abstracts that tokenise to < MIN_TOKENS)
    if n_total >= len(docs) - _dropped_allowance(len(docs)):
        with open(done_marker(a.model, a.year, a.chunk), "w") as fh:
            json.dump({"rows": n_total, "docs": len(docs), "finished":
                       datetime.datetime.now().isoformat(timespec="seconds"),
                       "seconds": round(dt, 1), "model_year": int(used)}, fh)
        print(f"  -> {done_marker(a.model, a.year, a.chunk)}")
        return 0
    print(f"  [warn] chunk holds {n_total:,} < {len(docs):,} documents: not marked done; resubmit to finish")
    return 1


if __name__ == "__main__":
    sys.exit(main())
