"""The PPPL scoring kernel shared by every scorer in src/scoring.

Pseudo-perplexity (Salazar et al. 2020): every WordPiece of the abstract is masked once, the negative
log-likelihood of the original token is read from the masked-language model, and

    mean_nll = mean over the scored tokens of -log p(token | rest)        PPPL = exp(mean_nll)

Tokenisation uses ``add_special_tokens=False, truncation=False``; [CLS] and [SEP] are added per window and are
never scored. Long abstracts are walked in windows of WINDOW = 254 content tokens ([CLS] + 254 + [SEP] = 256, the
training length) that start every STRIDE = 127 tokens:

    window 1   [CLS] doc[0:254]   [SEP]   ->  score doc[0:254]
    window 2   [CLS] doc[127:381] [SEP]   ->  score doc[254:381]   (doc[127:254] is context only)
    window 3   [CLS] doc[254:508] [SEP]   ->  score doc[381:508]

The scored ranges tile the document exactly once, so every token is scored once; a token at position >= 254 is
scored with 127-253 tokens of preceding context inside its window and with the following tokens up to the window's
end. A document of <= 254 tokens is one window. Log-softmax is taken in fp32 (USE_FP16 = False).

Output schema, one row per document (zstd parquet, one file per cohort):

    doc_id string, tokens list<string>, nll list<float32>, pppl float64 (= exp(mean_nll)), n_tokens int32,
    mean_nll float64, year int16 (the document's cohort year), model_year int16 (the checkpoint that scored it),
    n_windows int16, pppl_head float64 (PPPL over the first 254 tokens only), n_head int32

The functions below are the kernel of the production scorers (identical in each of them); each scorer adds its own
document set, output layout and resume logic.
"""
from __future__ import annotations

import glob
import math
import os

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

MAX_LENGTH = 256       # the model's window: [CLS] + 254 content + [SEP]
MIN_WORDS = 10         # whitespace words; shorter abstracts are not scored
MIN_TOKENS = 2
USE_FP16 = False       # fp32 log-softmax
COMPRESSION = "zstd"
WINDOW = MAX_LENGTH - 2      # 254 content tokens
STRIDE = WINDOW // 2         # 127: the first window's second half becomes context


def arrow_schema(id_col: str = "doc_id") -> pa.Schema:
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


def windows(n_tok: int):
    """Scored ranges tiling [0, n_tok) exactly once, with the window each is scored inside.

    Returns [(win_lo, win_hi, sc_lo, sc_hi), ...]: the window covers doc[win_lo:win_hi] and the NLL is kept only
    for doc[sc_lo:sc_hi]."""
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


def token_nll(text, model, tokenizer, device, batch_mask):
    """Mask each WordPiece once; return (tokens, per-token NLL, n_windows, n_head), or None if too short."""
    import torch
    with torch.no_grad():
        enc = tokenizer(text, truncation=False, add_special_tokens=False, return_tensors=None)
        body = enc["input_ids"]
        n_tok = len(body)
        if n_tok < MIN_TOKENS:
            return None
        cls_id, sep_id = tokenizer.cls_token_id, tokenizer.sep_token_id
        mid = tokenizer.mask_token_id
        nll = np.full(n_tok, np.nan, float)
        wins = windows(n_tok)
        for win_lo, win_hi, sc_lo, sc_hi in wins:
            ids = torch.tensor([cls_id] + body[win_lo:win_hi] + [sep_id])
            attn = torch.ones_like(ids)
            # positions to score, in window coordinates (+1 for the leading [CLS])
            pos = [sc - win_lo + 1 for sc in range(sc_lo, sc_hi)]
            for s0 in range(0, len(pos), batch_mask):
                bp = pos[s0:s0 + batch_mask]
                batch = ids.unsqueeze(0).repeat(len(bp), 1).clone()
                for r, p in enumerate(bp):
                    batch[r, p] = mid
                am = attn.unsqueeze(0).repeat(len(bp), 1)
                with torch.autocast(device_type="cuda", dtype=torch.float16,
                                    enabled=(USE_FP16 and device.type == "cuda")):
                    logits = model(input_ids=batch.to(device),
                                   attention_mask=am.to(device)).logits
                lp = torch.log_softmax(logits.float(), dim=-1)
                for r, p in enumerate(bp):
                    nll[win_lo + p - 1] = -lp[r, p, ids[p]].item()
        toks = tokenizer.convert_ids_to_tokens(body)
        keep = ~np.isnan(nll)
        if keep.sum() < MIN_TOKENS:
            return None
        n_head = int(min(n_tok, WINDOW))
        return np.array(toks)[keep], nll[keep], len(wins), n_head


def ok_text(t) -> bool:
    return isinstance(t, str) and len(t.split()) >= MIN_WORDS


def score_row(doc_id, text, year, model_year, model, tokenizer, device, batch_mask):
    """One output row (dict in the schema above), or None when the abstract yields fewer than MIN_TOKENS tokens."""
    out = token_nll(text, model, tokenizer, device, batch_mask)
    if out is None:
        return None
    tk, nl, n_win, n_head = out
    mean_nll = float(nl.mean())
    head = nl[:n_head]
    return {"doc_id": str(doc_id), "tokens": [str(t) for t in tk],
            "nll": [float(x) for x in nl], "pppl": math.exp(mean_nll),
            "n_tokens": int(len(tk)), "mean_nll": mean_nll,
            "year": int(year), "model_year": int(model_year),
            "n_windows": int(n_win),
            "pppl_head": math.exp(float(head.mean())),
            "n_head": int(len(head))}


def default_batch_mask(device) -> int:
    """Masked copies per forward pass: 256 on a GPU, 32 on CPU (the score does not depend on it)."""
    return 256 if device.type == "cuda" else 32


def fmt_dur(sec):
    if not np.isfinite(sec):
        return "?"
    d, r = divmod(int(max(0, sec)), 86400)
    h, r = divmod(r, 3600)
    m, s = divmod(r, 60)
    return f"{d}d {h:02d}h {m:02d}m" if d else (f"{h}h {m:02d}m" if h else f"{m}m {s:02d}s")


# ── Parts, consolidation, verification ───────────────────────────────────────────────────────────────────────────
def done_ids(pdir):
    """doc_ids already flushed. Every part file is read, so a restart is exact."""
    parts = glob.glob(f"{pdir}/part_*.parquet")
    ids = set()
    for p in parts:
        try:
            col = pq.ParquetFile(p).schema_arrow.names[0]
            ids |= set(pd.read_parquet(p, columns=[col])[col].astype(str))
        except Exception:
            print(f"  [warn] unreadable part {os.path.basename(p)} -> its docs will be rescored")
    return ids, len(parts)


def write_part(rows, pdir, k, atomic=False):
    """Write rows as the next free part_NNNNN.parquet of pdir; returns the next part index."""
    while os.path.exists(f"{pdir}/part_{k:05d}.parquet"):
        k += 1
    table = pa.Table.from_pylist(rows, schema=arrow_schema("doc_id"))
    if atomic:
        tmp = f"{pdir}/part_{k:05d}.parquet.tmp"
        pq.write_table(table, tmp, compression=COMPRESSION)
        os.replace(tmp, f"{pdir}/part_{k:05d}.parquet")
    else:
        pq.write_table(table, f"{pdir}/part_{k:05d}.parquet", compression=COMPRESSION)
    return k + 1


def consolidate_parts(parts, out):
    """Merge part files into one parquet, streamed; duplicate doc_ids are dropped (first kept). The file is written
    to <out>.tmp and renamed only after its footer is down. Returns (rows, duplicates dropped)."""
    if not parts:
        return 0, 0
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
        return 0, dropped
    writer.close()
    os.replace(tmp, out)
    if dropped:
        print(f"    [warn] dropped {dropped:,} duplicate rows while merging")
    print(f"    -> {out}  ({n:,} rows)")
    return n, dropped


def verify(path, label=""):
    """len(tokens) == len(nll) == n_tokens, no duplicate doc_id, pppl == exp(mean_nll). Returns True if all hold."""
    if not os.path.exists(path):
        return False
    d = pq.read_table(path, columns=["doc_id", "n_tokens", "pppl", "mean_nll", "model_year"]).to_pandas()
    bad = 0
    for b in pq.ParquetFile(path).iter_batches(batch_size=20_000, columns=["tokens", "nll", "n_tokens"]):
        bb = b.to_pandas()
        bad += int(((bb["tokens"].map(len) != bb["n_tokens"]) |
                    (bb["nll"].map(len) != bb["n_tokens"])).sum())
    dup = int(d["doc_id"].duplicated().sum())
    ok = bool(np.allclose(d["pppl"], np.exp(d["mean_nll"]), rtol=1e-9))
    w = pq.read_table(path, columns=["n_windows", "n_tokens", "n_head"]).to_pandas()
    print(f"    {label}  {len(d):>7,} docs  "
          f"len OK {not bad}  dup {dup}  pppl==exp(mean_nll) {ok}  "
          f"ckpt {int(d['model_year'].iloc[0]) if len(d) else -1}  median PPPL {d['pppl'].median():.2f}")
    print(f"      chunked {(w.n_windows > 1).mean() * 100:5.1f}% of docs  "
          f"(max {int(w.n_windows.max()) if len(w) else 0} windows)  "
          f"tokens beyond the head: {(w.n_tokens - w.n_head).sum():,}")
    return (bad == 0) and (dup == 0) and ok
