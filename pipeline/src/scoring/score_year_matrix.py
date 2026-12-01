#!/usr/bin/env python3
"""The year matrix of the contamination check (Supplementary Materials, sections S2.10 and S9.1): every sampled document scored by EVERY annual checkpoint.

    python src/scoring/score_year_matrix.py --plan                     # shards done / to do
    python src/scoring/score_year_matrix.py --chain Pat_BERT_filing    # the sweep of one chain (GPU)
    python src/scoring/score_year_matrix.py --consolidate              # all shards -> pppl_year_matrix.parquet

SAMPLE. scores.contamination/sample_{papers,patents_grant,patents_filing}.csv (id, abstract, year): 1,000 documents
per side, cohorts 1980-2020, drawn from the training corpora (seed 42). The `year` of a side is its corpus's cohort
year: publication year (paper; OA_BERT, OA_SciBERT), grant year (patent_grant; Pat_BERT, Pat_PatBERT), filing year
(patent_filing; Pat_BERT_filing, Pat_PatBERT_filing). The other patent clock is joined from patentsview.metadata_all
(patent_id, filing_year, grant_year), so both alignments exist for both patent families.

KERNEL. The sweep's own variant of the PPPL kernel: the abstract is tokenized with truncation to 256 tokens including
[CLS] and [SEP] (the first 254 WordPieces), every non-special token is masked once, fp32 log-softmax; no sliding
windows. allow_previous=False: a missing checkpoint is skipped, never substituted.

OUTPUT. <scores.contamination_matrix>/matrix/<chain>_<year>.parquet (doc_id, side, model, model_year, pppl, mean_nll,
n_tokens, paper_year | filing_year, grant_year), tokens/<chain>_<year>.parquet (doc_id, model, model_year, pos, token,
nll), and with --consolidate pppl_year_matrix.parquet. A shard is completed per document: documents already in a
shard are not rescored, so a larger sample only adds scorings. NB_OUT_ROOT replaces scores.contamination_matrix.
"""
from __future__ import annotations

import argparse
import gc
import glob
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.chains import chain_dir  # noqa: E402
from scitech.config import external  # noqa: E402

SIDE_MODELS = {"paper": ["OA_BERT", "OA_SciBERT"],
               "patent_grant": ["Pat_BERT", "Pat_PatBERT"],
               "patent_filing": ["Pat_BERT_filing", "Pat_PatBERT_filing"]}
TRAIN_CLOCK = {"OA_BERT": "pub", "OA_SciBERT": "pub", "Pat_BERT": "grant", "Pat_PatBERT": "grant",
               "Pat_BERT_filing": "filing", "Pat_PatBERT_filing": "filing"}
MODEL_SIDE = {m: s for s, ms in SIDE_MODELS.items() for m in ms}
SAMPLE_CSV = {"paper": "sample_papers.csv", "patent_grant": "sample_patents_grant.csv",
              "patent_filing": "sample_patents_filing.csv"}
MODEL_YEARS = list(range(1976, 2026))
MAX_LENGTH = 256
MIN_TOKENS = 2
USE_FP16 = False
COMPRESSION = "zstd"
SAVE_TOKENS = True

OUT = os.environ.get("NB_OUT_ROOT") or str(external("scores.contamination_matrix", must_exist=False))


# ── The sample ───────────────────────────────────────────────────────────────────────────────────────────────────
def load_sample(side):
    p = external("scores.contamination") / SAMPLE_CSV[side]
    idc = "work_id" if side == "paper" else "patent_id"
    df = pd.read_csv(p, dtype={idc: str})
    df = df.rename(columns={idc: "doc_id"}).assign(side=side)
    df["doc_id"] = df["doc_id"].astype(str)
    assert df["doc_id"].is_unique, f"duplicate doc_id in {p.name}"
    assert df["abstract"].map(lambda t: isinstance(t, str) and t.strip() != "").all(), f"empty abstract in {p.name}"
    return df


def lookup_meta(ids):
    """{patent_id: (filing_year, grant_year)} for the sampled patents, streamed."""
    out = {}
    meta = external("patentsview.metadata_all")
    for b in pq.ParquetFile(meta).iter_batches(batch_size=200_000, columns=["patent_id", "filing_year", "grant_year"]):
        for a, f, g in zip(b.column("patent_id").to_pylist(), b.column("filing_year").to_pylist(),
                           b.column("grant_year").to_pylist()):
            a = str(a)
            if a in ids and a not in out and f is not None and g is not None:
                out[a] = (int(f), int(g))
        if len(out) == len(ids):
            break
    return out


def load_samples(sides):
    sample = {}
    if "paper" in sides:
        sample["paper"] = load_sample("paper").rename(columns={"year": "paper_year"})
    pat = [s for s in sides if s.startswith("patent")]
    if pat:
        frames = {s: load_sample(s) for s in pat}
        meta = lookup_meta(set().union(*(set(f.doc_id) for f in frames.values())))
        for s, df in frames.items():
            train = "grant" if s == "patent_grant" else "filing"
            other = "filing" if train == "grant" else "grant"
            ix = {"filing": 0, "grant": 1}
            df = df.rename(columns={"year": f"{train}_year"})
            df[f"{other}_year"] = df["doc_id"].map(lambda i: meta[i][ix[other]] if i in meta else np.nan)
            n_miss = int(df[f"{other}_year"].isna().sum())
            if n_miss:
                print(f"  [warn] {s}: {n_miss} sampled patents have no metadata row: dropped")
                df = df.dropna(subset=[f"{other}_year"])
            df["filing_year"] = df["filing_year"].astype(int)
            df["grant_year"] = df["grant_year"].astype(int)
            assert (df["grant_year"] >= df["filing_year"]).all(), f"{s}: grant before filing"
            sample[s] = df
    return sample


# ── Shards ───────────────────────────────────────────────────────────────────────────────────────────────────────
def shard_path(model, year):
    return f"{OUT}/matrix/{model}_{year}.parquet"


def token_path(model, year):
    return f"{OUT}/tokens/{model}_{year}.parquet"


def shard_have(model, year):
    p = shard_path(model, year)
    if not os.path.exists(p):
        return set()
    try:
        return set(pd.read_parquet(p, columns=["doc_id"])["doc_id"].astype(str))
    except Exception:
        print(f"  [warn] {os.path.basename(p)} unreadable -> will be rescored")
        return set()


def token_nll(text, model, tokenizer, device, batch_mask):
    """Mask each non-special token of the truncated abstract once; return (tokens, per-token NLL)."""
    import torch
    with torch.no_grad():
        enc = tokenizer(text, truncation=True, max_length=MAX_LENGTH, return_tensors="pt")
        ids, attn = enc["input_ids"][0], enc["attention_mask"][0]
        special = tokenizer.get_special_tokens_mask(ids.tolist(), already_has_special_tokens=True)
        pos = [i for i in range(len(ids)) if special[i] == 0 and attn[i].item() == 1]
        if len(pos) < MIN_TOKENS:
            return None
        mid = tokenizer.mask_token_id
        nll = np.full(len(ids), np.nan, float)
        for s in range(0, len(pos), batch_mask):
            bp = pos[s:s + batch_mask]
            batch = ids.unsqueeze(0).repeat(len(bp), 1).clone()
            for r, p in enumerate(bp):
                batch[r, p] = mid
            am = attn.unsqueeze(0).repeat(len(bp), 1)
            with torch.autocast(device_type="cuda", dtype=torch.float16, enabled=(USE_FP16 and device.type == "cuda")):
                logits = model(input_ids=batch.to(device), attention_mask=am.to(device)).logits
            lp = torch.log_softmax(logits.float(), dim=-1)
            for r, p in enumerate(bp):
                nll[p] = -lp[r, p, ids[p]].item()
        toks = tokenizer.convert_ids_to_tokens(ids.tolist())
        keep = ~np.isnan(nll)
        return np.array(toks)[keep], nll[keep]


def score_shard(df, side, model, year, mgr, device, batch_mask):
    """Score the documents the shard lacks and merge them into it (written .tmp, then renamed)."""
    id_year = ["paper_year"] if side == "paper" else ["filing_year", "grant_year"]
    rows, tok_rows = [], []
    for r in df.itertuples(index=False):
        out = token_nll(r.abstract, mgr.model, mgr.tokenizer, device, batch_mask)
        if out is None:
            continue
        tk, nl = out
        mean_nll = float(nl.mean())
        rows.append(dict(doc_id=r.doc_id, side=side, model=model, model_year=int(year), pppl=math.exp(mean_nll),
                         mean_nll=mean_nll, n_tokens=int(len(tk)), **{c: int(getattr(r, c)) for c in id_year}))
        if SAVE_TOKENS:
            tok_rows.append(pd.DataFrame({"doc_id": r.doc_id, "model": model, "model_year": int(year),
                                          "pos": np.arange(len(tk), dtype=np.int16), "token": tk,
                                          "nll": nl.astype(np.float32)}))
    if not rows:
        return 0
    new = pd.DataFrame(rows)
    sp = shard_path(model, year)
    if os.path.exists(sp):
        try:
            new = pd.concat([pd.read_parquet(sp), new], ignore_index=True).drop_duplicates("doc_id", keep="last")
        except Exception:
            pass
    new.to_parquet(sp + ".tmp", index=False, compression=COMPRESSION)
    os.replace(sp + ".tmp", sp)
    if SAVE_TOKENS and tok_rows:
        tok = pd.concat(tok_rows, ignore_index=True)
        tp = token_path(model, year)
        if os.path.exists(tp):
            try:
                old = pd.read_parquet(tp)
                tok = pd.concat([old[~old.doc_id.isin(tok.doc_id)], tok], ignore_index=True)
            except Exception:
                pass
        tok.to_parquet(tp + ".tmp", index=False, compression=COMPRESSION)
        os.replace(tp + ".tmp", tp)
    return len(rows)


def sweep(chain):
    import torch
    from scoring.model_manager import AnnualMLMManager
    side = MODEL_SIDE[chain]
    sample = load_samples([side])[side]
    ids = set(sample.doc_id)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    batch_mask = 256 if device.type == "cuda" else 32
    for d in ("matrix", "tokens"):
        os.makedirs(f"{OUT}/{d}", exist_ok=True)
    mgr = AnnualMLMManager(str(chain_dir(chain)), device, chain)
    t0, total = time.time(), 0
    for y in MODEL_YEARS:
        missing = ids - shard_have(chain, y)
        if not missing:
            continue
        used = mgr.load_year(y, allow_previous=False)
        if used is None:
            print(f"  [skip] {chain} has no checkpoint for {y}")
            continue
        assert used == y, f"asked {y}, got {used}"
        mgr.model.eval()
        n = score_shard(sample[sample.doc_id.isin(missing)], side, chain, y, mgr, device, batch_mask)
        total += n
        print(f"  {chain:<19} {y}  {n:,} scored  ({time.time() - t0:.0f}s)", flush=True)
        gc.collect()
    mgr.unload()
    print(f"{total:,} scorings written -> {OUT}/matrix")


def consolidate():
    """All shards -> one long table restricted to the current sample, with the Delta columns and log PPPL."""
    sample = load_samples(list(SIDE_MODELS))
    keep_ids = set(pd.concat([s.doc_id for s in sample.values()]))
    mat = pd.concat([pd.read_parquet(p) for p in sorted(glob.glob(f"{OUT}/matrix/*.parquet"))], ignore_index=True)
    mat = mat[mat["doc_id"].astype(str).isin(keep_ids)].reset_index(drop=True)
    mat["side"] = mat["model"].map(MODEL_SIDE)
    mat["train_clock"] = mat["model"].map(TRAIN_CLOCK)
    for c in ("paper_year", "filing_year", "grant_year"):
        if c not in mat.columns:
            mat[c] = np.nan
    mat["delta_pub"] = mat["model_year"] - mat["paper_year"]
    mat["delta_filing"] = mat["model_year"] - mat["filing_year"]
    mat["delta_grant"] = mat["model_year"] - mat["grant_year"]
    mat["log_pppl"] = np.log(mat["pppl"])
    out = f"{OUT}/pppl_year_matrix.parquet"
    mat.to_parquet(out, index=False, compression=COMPRESSION)
    dups = int(mat.duplicated(["doc_id", "model", "model_year"]).sum())
    print(f"rows {len(mat):,}  duplicates {dups}  -> {out}")


def plan():
    sample = load_samples(list(SIDE_MODELS))
    for side, ms in SIDE_MODELS.items():
        ids = set(sample[side].doc_id)
        for m in ms:
            left = sum(len(ids - shard_have(m, y)) for y in MODEL_YEARS)
            print(f"  {side:<14} {m:<19} {len(ids):,} documents x {len(MODEL_YEARS)} checkpoints, {left:,} scorings left")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chain", choices=sorted(MODEL_SIDE))
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--consolidate", action="store_true")
    a = ap.parse_args()
    if a.plan:
        plan()
    elif a.consolidate:
        consolidate()
    elif a.chain:
        sweep(a.chain)
    else:
        ap.error("--chain, --plan or --consolidate")
    return 0


if __name__ == "__main__":
    sys.exit(main())
