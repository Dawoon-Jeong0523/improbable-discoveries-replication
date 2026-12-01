#!/usr/bin/env python3
"""Cross-domain all_tokens PPPL for the PPP pair documents.

Every pair PAPER is scored by the PATENT chain (Pat_BERT_filing) and every pair PATENT by the PAPER
chain (OA_BERT): how the abstract reads to the other community. The kernel, the constants and the
output schema are those of `score_ppp.py`, so with a document's own-domain
score O (scores.ppp, scores.ppp_rev) the cross score X of this folder gives the gap G = X - O on the
same tokens (the two chains share one WordPiece vocabulary: bert-base-uncased, 30,522 pieces).

    python src/scoring/score_ppp_cross.py --build-docs                 # the document lists with their checkpoint (CPU)
    python src/scoring/score_ppp_cross.py --plan                       # units done / to do, no GPU
    python src/scoring/score_ppp_cross.py --side paper --model-year 2004
    python src/scoring/score_ppp_cross.py --selftest                   # the kernel reproduces stored own-domain scores

THE CHECKPOINT: min(document year, earliest twin year) - 1.
A paper published after its paired patent was filed would otherwise be scored by a patent checkpoint
that has already trained on that patent's abstract: its own twin, the same discovery in the other
domain's words. Non-pair documents have no twin, so the standard lag (year - 1) would make pair
documents look closer to the other domain than they are. The checkpoint used here has seen neither
the document's year nor any of its twins:

    paper   year t, twin patents filed f_1..f_k   ->  Pat_BERT_filing @ min(t, min f_j) - 1
    patent  filed f, twin papers of years t_1..t_k ->  OA_BERT        @ min(f, min t_j) - 1

A twin paper's year is the earlier of the pair table's paper year and its training-corpus year
(`paper_corpus_year` of the revised pair table); a twin patent's year is its filing year (the filing
chain's cohort). Twins dated before 1976 are in no checkpoint's training data (the chains cover
1976-2025) and do not move the checkpoint. A document that precedes all its twins is scored exactly as
the standard lag-one rule would score it (`year - model_year == 1`); `model_year` is stored per row.

TEXT: the abstract behind the manuscript's own-domain score. Papers whose abstract was revised and
re-scored (`paper_rev_paper_year.parquet` of scores.ppp_docs, the scores.ppp_rev rows) are scored on the revised
text, every other paper on the original (`paper_paper_year.parquet`); patents on
`patent_filing_year.parquet`.

UNIT OF WORK: one (side, model year) pair = one checkpoint load. Output
    <scores.ppp_cross>/<chain>/<side>_m<model year>.parquet
with the schema of scores.ppp (doc_id, tokens, nll, pppl, n_tokens, mean_nll, year, model_year,
n_windows, pppl_head, n_head); `year` is the document's cohort year.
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
import pyarrow as pa
import pyarrow.parquet as pq
import torch
from tqdm.auto import tqdm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.chains import chain_dir  # noqa: E402
from scitech.config import external  # noqa: E402
from scoring.model_manager import AnnualMLMManager, get_available_years  # noqa: E402

MODEL_DIR = {"OA_BERT": str(chain_dir("OA_BERT")),                    # papers, publication year
             "Pat_BERT_filing": str(chain_dir("Pat_BERT_filing"))}   # patents, filing year
CROSS_MODEL = {"paper": "Pat_BERT_filing", "patent": "OA_BERT"}     # each side by the OTHER domain's chain
OWN_MODEL = {"paper": "OA_BERT", "patent": "Pat_BERT_filing"}       # (self-test only)

PAIRS_REV = str(external("pairs.ppp_links_rev"))
PAIRS = str(external("pairs.ppp_links"))
SRC_DOCS = str(external("scores.ppp_docs"))
SRC = {"paper": f"{SRC_DOCS}/paper_paper_year.parquet", "paper_rev": f"{SRC_DOCS}/paper_rev_paper_year.parquet",
       "patent": f"{SRC_DOCS}/patent_filing_year.parquet"}
OWN_SCORES = {"paper": str(external("scores.ppp")) + "/OA_BERT/paper_{year}.parquet",
              "patent": str(external("scores.ppp")) + "/Pat_BERT_filing/clock_filing/patent_{year}.parquet"}

# ── Scoring constants, identical to score_ppp.py ────────────────────────────────────────────────────────────
MAX_LENGTH = 256       # the model's window: [CLS] + 254 content + [SEP]
MIN_WORDS = 10
MIN_TOKENS = 2
USE_FP16 = False       # fp32 -> PPPL matches compute_pppl to float noise
FLUSH_EVERY = 2000
COMPRESSION = "zstd"
WINDOW = MAX_LENGTH - 2      # 254 content tokens
STRIDE = WINDOW // 2         # 127 -> the first window's second half becomes context
YEAR_MIN, YEAR_MAX = 1980, 2025        # document cohorts, as in scores.ppp
CKPT_MIN, CKPT_MAX = 1976, 2025        # the chains' checkpoints; a twin dated before CKPT_MIN is in no training set

DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
BATCH_MASK = 256 if DEVICE.type == "cuda" else 32

OUT_ROOT = os.environ.get("NB_OUT_ROOT") or str(external("scores.ppp_cross", must_exist=False))
DOCS_DIR = os.environ.get("NB_DOCS_DIR") or str(external("scores.ppp_cross_docs", must_exist=False))


def arrow_schema(id_col):
    return pa.schema([
        (id_col, pa.string()),
        ("tokens", pa.list_(pa.string())),
        ("nll", pa.list_(pa.float32())),
        ("pppl", pa.float64()),
        ("n_tokens", pa.int32()),
        ("mean_nll", pa.float64()),
        ("year", pa.int16()),
        ("model_year", pa.int16()),
        ("n_windows", pa.int16()),      # 1 = fitted the window, >1 = was chunked
        ("pppl_head", pa.float64()),    # exp(mean nll over the first WINDOW tokens only)
        ("n_head", pa.int32()),         # tokens in that head
    ])


# ── Document lists with their checkpoint ──────────────────────────────────────────────────
def docs_path(side):
    return f"{DOCS_DIR}/{side}.parquet"


def twin_years():
    """Every pair of the two pair tables with the years that date each side as a twin.

    Returns (paper -> earliest filing year of its twin patents, patent -> earliest year of its twin
    papers), each over twins dated CKPT_MIN or later (earlier ones are in no checkpoint)."""
    cols = ["paperid", "patent_id", "paper_year", "filing_year"]
    a = pq.read_table(PAIRS_REV, columns=cols + ["paper_corpus_year"]).to_pandas()
    b = pq.read_table(PAIRS, columns=cols).to_pandas()
    b["paper_corpus_year"] = np.nan
    t = pd.concat([a, b], ignore_index=True).dropna(subset=["paperid", "patent_id"])
    t["paperid"], t["patent_id"] = t.paperid.astype(str), t.patent_id.astype(str)
    for c in ("paper_year", "filing_year", "paper_corpus_year"):
        t[c] = pd.to_numeric(t[c], errors="coerce")
    # a twin paper is in the paper chain from the earlier of its two years; a twin patent from its filing year
    t["paper_twin_year"] = t[["paper_year", "paper_corpus_year"]].min(axis=1)
    pat_of_paper = t[t.filing_year >= CKPT_MIN].groupby("paperid").filing_year.min()
    pap_of_patent = t[t.paper_twin_year >= CKPT_MIN].groupby("patent_id").paper_twin_year.min()
    n_twins = {"paper": t.drop_duplicates(["paperid", "patent_id"]).groupby("paperid").size(),
               "patent": t.drop_duplicates(["paperid", "patent_id"]).groupby("patent_id").size()}
    return {"paper": pat_of_paper, "patent": pap_of_patent}, n_twins, len(t.drop_duplicates(["paperid", "patent_id"]))


def build_docs(force=False):
    """One row per pair document with its text, its year and the checkpoint that scores it."""
    os.makedirs(DOCS_DIR, exist_ok=True)
    if all(os.path.exists(docs_path(s)) for s in ("paper", "patent")) and not force:
        print(f"  docs lists present in {DOCS_DIR} (use --force to rebuild)")
        return
    twins, n_twins, n_pairs = twin_years()
    print(f"pairs (both pair tables, distinct): {n_pairs:,}")
    for side in ("paper", "patent"):
        d = pd.read_parquet(SRC[side], columns=["doc_id", "abstract", "year"])
        d["doc_id"] = d.doc_id.astype(str)
        d["text_source"] = "original"
        if side == "paper":
            r = pd.read_parquet(SRC["paper_rev"], columns=["doc_id", "abstract", "year"])
            r["doc_id"] = r.doc_id.astype(str)
            r["text_source"] = "revised"
            n_over = int(d.doc_id.isin(r.doc_id).sum())
            d = pd.concat([d[~d.doc_id.isin(r.doc_id)], r], ignore_index=True)
            print(f"  paper: {len(r):,} revised abstracts ({n_over:,} replace an original, {len(r) - n_over:,} are new)")
        assert not d.doc_id.duplicated().any(), "a document twice in the source lists"
        d["year"] = d.year.astype(int)
        d = d[(d.year >= YEAR_MIN) & (d.year <= YEAR_MAX)]
        d = d[d.abstract.astype(str).str.split().str.len() >= MIN_WORDS].reset_index(drop=True)
        d["twin_min_year"] = d.doc_id.map(twins[side])
        d["n_twins"] = d.doc_id.map(n_twins[side]).fillna(0).astype(int)
        my = np.fmin(d.year.to_numpy(float), d.twin_min_year.to_numpy(float)) - 1      # fmin ignores a missing twin year
        d["model_year"] = my.astype(int)
        n0 = len(d)
        d = d[(d.model_year >= CKPT_MIN) & (d.model_year <= CKPT_MAX)].reset_index(drop=True)
        gap = d.year - d.model_year
        tmp = docs_path(side) + ".tmp"
        d[["doc_id", "abstract", "year", "twin_min_year", "n_twins", "model_year", "text_source"]].to_parquet(tmp, index=False, compression=COMPRESSION)
        os.replace(tmp, docs_path(side))
        print(f"  {side}: {len(d):,} documents (of {n0:,}; {n0 - len(d):,} without a usable checkpoint), years {d.year.min()}-{d.year.max()}, "
              f"checkpoints {d.model_year.min()}-{d.model_year.max()} -> {CROSS_MODEL[side]}")
        print(f"      scored as the standard lag would (year - checkpoint = 1): {(gap == 1).mean():.1%}; "
              f"earlier because a twin came first: {(gap > 1).mean():.1%} (median gap {int(gap[gap > 1].median()) if (gap > 1).any() else 0} y, "
              f"99th percentile {int(gap.quantile(.99))} y); without a dated twin: {d.twin_min_year.isna().mean():.1%}")
        del d
        gc.collect()


def load_docs(side, model_year=None):
    d = pd.read_parquet(docs_path(side))
    return d[d.model_year == model_year].reset_index(drop=True) if model_year is not None else d


# ── Scorer, as in score_ppp.py ──────────────────────────────────────────────────────────────────────
def _windows(n_tok):
    """Scored ranges tiling [0, n_tok) exactly once, with the window each is scored inside.

    Returns [(win_lo, win_hi, sc_lo, sc_hi), ...]: the window covers doc[win_lo:win_hi] and
    the NLL is kept only for doc[sc_lo:sc_hi]. Every scored token therefore sits inside a
    window that also holds its neighbours."""
    if n_tok <= WINDOW:
        return [(0, n_tok, 0, n_tok)]
    out = [(0, WINDOW, 0, WINDOW)]
    start = STRIDE
    while True:
        win_hi = min(start + WINDOW, n_tok)
        sc_lo = out[-1][3]
        if sc_lo >= n_tok:
            break
        out.append((start, win_hi, sc_lo, win_hi))
        if win_hi >= n_tok:
            break
        start += STRIDE
    return out


@torch.no_grad()
def token_nll(text, model, tokenizer):
    """Mask each maskable WordPiece once; return (tokens, per-token NLL, n_windows, n_head)."""
    enc = tokenizer(text, truncation=False, add_special_tokens=False,
                    return_tensors=None)
    body = enc["input_ids"]
    n_tok = len(body)
    if n_tok < MIN_TOKENS:
        return None
    cls_id, sep_id = tokenizer.cls_token_id, tokenizer.sep_token_id
    mid = tokenizer.mask_token_id
    nll = np.full(n_tok, np.nan, float)

    wins = _windows(n_tok)
    for win_lo, win_hi, sc_lo, sc_hi in wins:
        ids = torch.tensor([cls_id] + body[win_lo:win_hi] + [sep_id])
        attn = torch.ones_like(ids)
        # positions to score, in window coordinates (+1 for the leading [CLS])
        pos = [sc - win_lo + 1 for sc in range(sc_lo, sc_hi)]
        for s0 in range(0, len(pos), BATCH_MASK):
            bp = pos[s0:s0 + BATCH_MASK]
            batch = ids.unsqueeze(0).repeat(len(bp), 1).clone()
            for r, p in enumerate(bp):
                batch[r, p] = mid
            am = attn.unsqueeze(0).repeat(len(bp), 1)
            with torch.autocast(device_type="cuda", dtype=torch.float16,
                                enabled=(USE_FP16 and DEVICE.type == "cuda")):
                logits = model(input_ids=batch.to(DEVICE),
                               attention_mask=am.to(DEVICE)).logits
            lp = torch.log_softmax(logits.float(), dim=-1)
            for r, p in enumerate(bp):
                nll[win_lo + p - 1] = -lp[r, p, ids[p]].item()

    toks = tokenizer.convert_ids_to_tokens(body)
    keep = ~np.isnan(nll)
    if keep.sum() < MIN_TOKENS:
        return None
    n_head = int(min(n_tok, WINDOW))
    return np.array(toks)[keep], nll[keep], len(wins), n_head


def ok_text(t):
    return isinstance(t, str) and len(t.split()) >= MIN_WORDS


def fmt_dur(sec):
    if not np.isfinite(sec):
        return "?"
    d, r = divmod(int(max(0, sec)), 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    return f"{d}d {h:02d}h {m:02d}m" if d else (f"{h}h {m:02d}m" if h else f"{m}m {s:02d}s")


# ── Units: (side, model year) ─────────────────────────────────────────────────────────────
def part_dir(side, my):
    return f"{OUT_ROOT}/_parts/{CROSS_MODEL[side]}_{side}_m{my}"


def final_path(side, my):
    return f"{OUT_ROOT}/{CROSS_MODEL[side]}/{side}_m{my}.parquet"


def done_ids(pdir):
    """doc_ids already flushed. Every part file is read, so a restart is exact."""
    parts = glob.glob(f"{pdir}/part_*.parquet")
    ids = set()
    for p in parts:
        try:
            ids |= set(pd.read_parquet(p, columns=["doc_id"])["doc_id"].astype(str))
        except Exception:
            print(f"  [warn] unreadable part {os.path.basename(p)} -> its docs will be rescored")
    return ids, len(parts)


def unit_is_done(side, my, n_expected=None, quiet=False):
    """Complete only if the final parquet opens AND holds every scoreable document of the unit."""
    f = final_path(side, my)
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


def score_unit(side, my, mgr, docs, bar):
    pdir = part_dir(side, my)
    os.makedirs(pdir, exist_ok=True)
    os.makedirs(os.path.dirname(final_path(side, my)), exist_ok=True)
    seen, k = done_ids(pdir)
    if seen:
        print(f"    resuming — {len(seen):,} docs already in {k} part files")
    schema = arrow_schema("doc_id")
    rows = []

    def flush():
        nonlocal rows, k
        if not rows:
            return
        while os.path.exists(f"{pdir}/part_{k:05d}.parquet"):
            k += 1
        tmp = f"{pdir}/part_{k:05d}.parquet.tmp"
        pq.write_table(pa.Table.from_pylist(rows, schema=schema), tmp, compression=COMPRESSION)
        os.replace(tmp, f"{pdir}/part_{k:05d}.parquet")
        k += 1
        rows = []

    n = 0
    for r in docs.itertuples(index=False):
        bar.update(1)
        did = str(r.doc_id)
        if did in seen or not ok_text(r.abstract):
            continue
        out = token_nll(r.abstract, mgr.model, mgr.tokenizer)
        if out is None:
            continue
        tk, nl, n_win, n_head = out
        mean_nll = float(nl.mean())
        head = nl[:n_head]
        rows.append({"doc_id": did, "tokens": [str(t) for t in tk],
                     "nll": [float(x) for x in nl], "pppl": math.exp(mean_nll),
                     "n_tokens": int(len(tk)), "mean_nll": mean_nll,
                     "year": int(r.year), "model_year": int(my),
                     "n_windows": int(n_win),
                     "pppl_head": math.exp(float(head.mean())),
                     "n_head": int(len(head))})
        n += 1
        if n % FLUSH_EVERY == 0:
            flush()
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
    flush()
    return n


def consolidate(side, my):
    """Merge the parts into one parquet, streamed. Rename only after the footer is down."""
    pdir, out = part_dir(side, my), final_path(side, my)
    parts = sorted(glob.glob(f"{pdir}/part_*.parquet"))
    if not parts:
        print(f"    no parts for {side} m{my}")
        return 0
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp = out + ".tmp"
    writer, n, dropped = None, 0, 0
    seen = set()
    for p in parts:
        t = pq.read_table(p)
        keep = []
        for did in t.column("doc_id").to_pylist():
            fresh = did not in seen
            seen.add(did)
            keep.append(fresh)
        if not all(keep):
            dropped += keep.count(False)
            t = t.filter(pa.array(keep))
        if t.num_rows == 0:
            continue
        if writer is None:
            writer = pq.ParquetWriter(tmp, t.schema, compression=COMPRESSION)
        writer.write_table(t)
        n += t.num_rows
    if writer is None:
        return 0
    writer.close()
    os.replace(tmp, out)
    if dropped:
        print(f"    [warn] dropped {dropped:,} duplicate rows while merging")
    print(f"    -> {out}  ({n:,} rows)")
    return n


def verify(side, my, n_docs=None):
    f = final_path(side, my)
    if not os.path.exists(f):
        return False
    d = pq.read_table(f, columns=["doc_id", "n_tokens", "pppl", "mean_nll", "year", "model_year"]).to_pandas()
    bad = 0
    for b in pq.ParquetFile(f).iter_batches(batch_size=20_000, columns=["tokens", "nll", "n_tokens"]):
        bb = b.to_pandas()
        bad += int(((bb["tokens"].map(len) != bb["n_tokens"]) | (bb["nll"].map(len) != bb["n_tokens"])).sum())
    dup = int(d["doc_id"].duplicated().sum())
    ok = bool(np.allclose(d["pppl"], np.exp(d["mean_nll"]), rtol=1e-9))
    ck = bool((d["model_year"] == my).all() and (d["year"] > d["model_year"]).all())
    full = True if n_docs is None else len(d) >= n_docs
    print(f"    {side} m{my}  {len(d):>7,} docs  len OK {not bad}  dup {dup}  pppl==exp(mean_nll) {ok}  "
          f"checkpoint {my} for every row and before every document's year {ck}  median PPPL {d['pppl'].median():.2f}")
    return (bad == 0) and (dup == 0) and ok and ck and full


def units(side):
    """(model year, documents) of the side's units, in year order."""
    d = pd.read_parquet(docs_path(side), columns=["doc_id", "abstract", "model_year"])
    d = d[d.abstract.map(ok_text)]
    return sorted((int(y), int(n)) for y, n in d.groupby("model_year").size().items())


RATE = {"paper": 0.45, "patent": 0.15}      # seconds per document at which --plan costs the work (a plan figure only)


def plan(verbose=True):
    todo = []
    for side in ("paper", "patent"):
        ck = set(get_available_years(MODEL_DIR[CROSS_MODEL[side]]))
        us = units(side)
        n_done = sum(n for y, n in us if unit_is_done(side, y, n, quiet=True))
        left = [(y, n) for y, n in us if not unit_is_done(side, y, n, quiet=True)]
        miss = [y for y, _ in left if y not in ck]
        todo += [(side, y, n) for y, n in left if y in ck]
        if verbose:
            print(f"  {side:<7} -> {CROSS_MODEL[side]:<16} {len(us)} units  done {n_done:>8,} docs  to do {sum(n for _, n in left):>8,} docs "
                  f"({len(left)} units)" + (f"  NO CHECKPOINT for {miss}" if miss else ""))
    sec = sum(n * RATE[s] for s, _, n in todo)
    if verbose:
        print(f"\n{sum(n for _, _, n in todo):,} scorings in {len(todo)} units  ~{fmt_dur(sec)} of GPU time "
              f"(~{fmt_dur(sec / 4)} on four GPUs)")
    return todo


def task_list():
    """The units still to do, costliest first, as 'side.modelyear' entries joined by ':' (for sbatch --export)."""
    todo = sorted(plan(verbose=False), key=lambda t: -t[2] * RATE[t[0]])
    return ":".join(f"{s}.{y}" for s, y, _ in todo)


def selftest(n=6):
    """The kernel and the text path reproduce stored own-domain scores (original abstracts, standard lag)."""
    worst = 0.0
    for side, year in (("paper", 2005), ("patent", 2005)):
        ref = pq.ParquetFile(OWN_SCORES[side].format(year=year)).read_row_group(0, columns=["doc_id", "tokens", "mean_nll", "model_year"]).to_pandas()
        src = pd.read_parquet(SRC[side], columns=["doc_id", "abstract", "year"])
        src["doc_id"] = src.doc_id.astype(str)
        ref = ref[ref.doc_id.astype(str).isin(src.doc_id)].head(n)
        mgr = AnnualMLMManager(MODEL_DIR[OWN_MODEL[side]], DEVICE, OWN_MODEL[side])
        used = mgr.load_year(int(ref.model_year.iloc[0]), allow_previous=False)
        assert used == int(ref.model_year.iloc[0])
        mgr.model.eval()
        text = src.set_index("doc_id").abstract
        for r in ref.itertuples(index=False):
            tk, nl, _, _ = token_nll(text[str(r.doc_id)], mgr.model, mgr.tokenizer)
            same = list(tk) == list(r.tokens)
            diff = abs(float(nl.mean()) - r.mean_nll)
            worst = max(worst, diff)
            print(f"  {side} {r.doc_id}: tokens equal {same}, mean NLL {float(nl.mean()):.6f} vs stored {r.mean_nll:.6f} (|diff| {diff:.2e})")
            assert same, "tokens differ from the stored own-domain score"
        mgr.unload()
    print(f"selftest: largest |difference| in mean NLL {worst:.2e} on {DEVICE.type}")
    return 0 if worst < 2e-3 else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--side", choices=["paper", "patent"])
    ap.add_argument("--model-year", type=int)
    ap.add_argument("--plan", action="store_true")
    ap.add_argument("--task-list", action="store_true")
    ap.add_argument("--build-docs", action="store_true")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--consolidate-only", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="score only the first N documents of the unit (smoke test)")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()

    if a.build_docs:
        build_docs(force=a.force)
        return 0
    if a.selftest:
        return selftest()
    if a.task_list:
        print(task_list())
        return 0
    if a.plan:
        print(f"output : {OUT_ROOT}\ndocs   : {DOCS_DIR}\n")
        plan()
        return 0
    if not (a.side and a.model_year):
        ap.error("--side and --model-year are required (or use --build-docs / --plan / --selftest)")

    side, my, model = a.side, a.model_year, CROSS_MODEL[a.side]
    docs = load_docs(side, my)
    docs = docs[docs.abstract.map(ok_text)].reset_index(drop=True)
    if a.limit:
        docs = docs.head(a.limit)
    print(f"device : {DEVICE}{' — ' + torch.cuda.get_device_name(0) if DEVICE.type == 'cuda' else ''}")
    print(f"unit   : {side} documents with checkpoint {my}  ({len(docs):,} docs, years {docs.year.min() if len(docs) else '-'}"
          f"-{docs.year.max() if len(docs) else '-'})  ->  {model} @ {my}")
    print(f"output : {final_path(side, my)}")
    if a.consolidate_only:
        consolidate(side, my)
        return 0 if verify(side, my) else 1
    if not len(docs):
        print("  no documents in this unit")
        return 0
    if unit_is_done(side, my, len(docs)) and not a.force:
        print("  already complete — skipping")
        return 0
    assert (docs.year > my).all(), "a document dated at or before its checkpoint"
    if DEVICE.type != "cuda" and os.environ.get("NB_ALLOW_CPU") != "1":
        # A GPU task that cannot see its GPU would otherwise crawl on the CPU for days while holding the slot.
        print("[ERROR] no CUDA device visible to torch — refusing to score on the CPU (set NB_ALLOW_CPU=1 for a smoke test)")
        return 3

    mgr = AnnualMLMManager(MODEL_DIR[model], DEVICE, model)
    # allow_previous=False, as in score_ppp.py: exactly this checkpoint, or nothing.
    used = mgr.load_year(my, allow_previous=False)
    assert used is not None, f"checkpoint {my} does not exist in {MODEL_DIR[model]}"
    assert used == my, f"asked {my}, got {used}"
    mgr.model.eval()

    t0 = time.time()
    bar = tqdm(total=len(docs), unit="doc", desc=f"{side} m{my}", smoothing=0.02, dynamic_ncols=True, mininterval=60)
    n = score_unit(side, my, mgr, docs, bar)
    bar.close()
    mgr.unload()
    print(f"  scored {n:,} in {fmt_dur(time.time() - t0)}")
    consolidate(side, my)
    return 0 if verify(side, my, None if a.limit else len(docs)) else 1


if __name__ == "__main__":
    sys.exit(main())
