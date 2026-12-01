#!/usr/bin/env python3
"""End-to-end example on the synthetic corpus in example_data/: train two short chains, reload their checkpoints and
score documents with the lag-one rule, using the production scripts unchanged.

    python src/training/example_data/make_example_data.py      # (re)write the synthetic corpus (already in the folder)
    python src/training/run_example.py                         # CPU is enough; see run_example.sbatch
    python src/training/run_example.py --max-steps 2           # fewer optimizer steps per year (faster)

The script writes <run>/paths.yaml, which maps the external-input keys to example_data/ and the output keys to <run>/
(default src/training/example_runs/), and runs every step with SCITECH_PATHS=<run>/paths.yaml:

  1. train_chain.py paper_bert and patent_bert_filing over 1976-1979 (NB_END_YEAR=1979), initialized from
     bert-base-uncased in the local Hugging Face cache (HF_HUB_OFFLINE=1; models.hf_cache of paths.local.yaml or
     --hf-cache or HF_HOME);
  2. score_patent_corpus.py: filing cohorts 1977-1979 with Pat_BERT_filing checkpoints 1976-1978;
  3. score_paper_corpus.py: a manifest for 1977-1979 (one chunk per year), publication cohorts 1977-1979 with OA_BERT
     checkpoints 1976-1978, consolidated per year;
  4. score_ppp.py: the example pairs (paper and patent sides);
  5. checks: the score-file schema, model_year == year - 1 in every row, pppl == exp(mean_nll), one NLL per token,
     identical scores for a document scored by two scorers, and a direct re-score of one document with the reloaded
     checkpoint (kernel.score_row) that reproduces the stored value.

Outputs (git-ignored): <run>/checkpoints/<chain>/<year>/{final_model,final_tokenizer}, <run>/scores/... in the
production layout, <run>/example_scores.csv (one row per scored document) and <run>/summary.json.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT / "src"
EX = HERE / "example_data"
YEARS = [1976, 1977, 1978, 1979]
PATHS_HEADER = "# Paths of the synthetic example run (written by src/training/run_example.py)"
SCORED = [1977, 1978, 1979]
SCHEMA = {"doc_id": "string", "tokens": "list<element: string>", "nll": "list<element: float>", "pppl": "double",
          "n_tokens": "int32", "mean_nll": "double", "year": "int16", "model_year": "int16", "n_windows": "int16",
          "pppl_head": "double", "n_head": "int32"}


def hf_cache(arg):
    if arg:
        return arg
    try:
        sys.path.insert(0, str(SRC))
        from scitech.config import external
        return str(external("models.hf_cache"))
    except Exception:
        return os.environ.get("HF_HOME", "")


def write_paths(run: Path, cache: str) -> Path:
    keys = {
        "training_corpora": {"paper_by_year": EX / "paper", "paper_by_year_with_id": EX / "paper",
                             "patent_filing_year": EX / "patent_filing",
                             "patent_grant_year": run / "unused_patent_grant_year"},
        "models": {"hf_cache": cache, "checkpoints_root": run / "checkpoints"},
        "scores": {"root": run / "scores", "ppp": run / "scores" / "PPP", "ppp_docs": run / "scores" / "PPP_docs"},
        "pairs": {"ppp_links": EX / "pairs" / "PPP_df_wabstract.parquet"},
    }
    lines = [PATHS_HEADER]
    for sec, kv in keys.items():
        lines.append(f"{sec}:")
        lines += [f'  {k}: "{v}"' for k, v in kv.items()]
    p = run / "paths.yaml"
    p.write_text("\n".join(lines) + "\n")
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run-dir", default=str(HERE / "example_runs"))
    ap.add_argument("--hf-cache", default=None)
    ap.add_argument("--max-steps", type=int, default=None, help="optimizer steps per year (default: one full epoch)")
    a = ap.parse_args()

    run = Path(a.run_dir).resolve()
    if run.exists():
        mine = run / "paths.yaml"
        if any(run.iterdir()) and not (mine.is_file() and mine.read_text().startswith(PATHS_HEADER)):
            sys.exit(f"{run} exists and was not written by this example: give an empty or a new folder as --run-dir")
        shutil.rmtree(run)              # a folder of an earlier example run: every run starts from the base model
    (run / "tmp").mkdir(parents=True)
    # Temporary files stay in the run folder, unless its path is too long for the Unix sockets that the tokenization
    # workers open in the temporary folder (such a path holds about 100 characters); then the system's default is used
    tmp = {"TMPDIR": str(run / "tmp")} if len(str(run / "tmp")) <= 70 else {}
    cache = hf_cache(a.hf_cache)
    paths = write_paths(run, cache)
    threads = os.environ.get("SLURM_CPUS_PER_TASK") or str(min(8, os.cpu_count() or 1))
    env = dict(os.environ, SCITECH_PATHS=str(paths), HF_HOME=cache, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
               HF_DATASETS_CACHE=str(run / "hf_datasets"), TOKENIZERS_PARALLELISM="false", **tmp,
               OMP_NUM_THREADS=threads, MKL_NUM_THREADS=threads, PYTHONUNBUFFERED="1",
               NB_END_YEAR=str(YEARS[-1]), NB_MANIFEST=str(run / "chunks.json"),
               NB_YEAR_MIN=str(SCORED[0]), NB_YEAR_MAX=str(SCORED[-1]),
               NB_DOCS_YEAR_MIN=str(SCORED[0]), NB_DOCS_YEAR_MAX=str(SCORED[-1]))
    timings = {}

    def step(name, script, *args):
        cmd = [sys.executable, str(SRC / script), *map(str, args)]
        print(f"\n######## {name}: {' '.join(cmd[1:])}", flush=True)
        t0 = time.time()
        subprocess.run(cmd, env=env, check=True)
        timings[name] = round(time.time() - t0, 1)
        print(f"######## {name}: {timings[name]:.1f} s", flush=True)

    steps = ["--max-steps", a.max_steps] if a.max_steps else []
    step("train paper_bert", "training/train_chain.py", "paper_bert", *steps)
    step("train patent_bert_filing", "training/train_chain.py", "patent_bert_filing", *steps)
    for y in SCORED:
        step(f"score patents {y}", "scoring/score_patent_corpus.py", "--model", "Pat_BERT_filing", "--year", y)
    step("paper manifest", "scoring/score_paper_corpus.py", "--build-manifest")
    for y in SCORED:
        step(f"score papers {y}", "scoring/score_paper_corpus.py", "--model", "OA_BERT", "--year", y, "--chunk", 0)
    step("consolidate papers", "scoring/score_paper_corpus.py", "--consolidate", "--model", "OA_BERT",
         "--from", SCORED[0], "--to", SCORED[-1])
    step("pair documents", "scoring/score_ppp.py", "--build-docs")
    for y in SCORED:
        step(f"score pair papers {y}", "scoring/score_ppp.py", "--side", "paper", "--model", "OA_BERT", "--year", y)
        step(f"score pair patents {y}", "scoring/score_ppp.py", "--side", "patent", "--model", "Pat_BERT_filing",
             "--year", y)

    # ── checks ────────────────────────────────────────────────────────────────────────────────────────────────────
    os.environ.update(SCITECH_PATHS=str(paths), HF_HOME=cache, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    sys.path.insert(0, str(SRC))
    from scitech import config
    config._paths.cache_clear()          # from here on the example paths, never paths.local.yaml
    ckpt = run / "checkpoints"
    import numpy as np
    import pandas as pd
    import pyarrow.parquet as pq

    files = {("patent", "corpus"): [run / f"scores/PatentCorpus/Pat_BERT_filing/clock_filing/patent_{y}.parquet" for y in SCORED],
             ("paper", "corpus"): [run / f"scores/PaperCorpusAll/OA_BERT/paper_{y}.parquet" for y in SCORED],
             ("paper", "pairs"): [run / f"scores/PPP/OA_BERT/paper_{y}.parquet" for y in SCORED],
             ("patent", "pairs"): [run / f"scores/PPP/Pat_BERT_filing/clock_filing/patent_{y}.parquet" for y in SCORED]}
    frames, checks = [], {}
    for (domain, scorer), fs in files.items():
        for f in fs:
            schema = {fld.name: str(fld.type) for fld in pq.read_schema(f)}
            assert schema == SCHEMA, f"{f}: schema {schema}"
            d = pq.read_table(f).to_pandas()
            assert (d.model_year == d.year - 1).all(), f"{f}: model_year != year - 1"
            assert np.allclose(d.pppl, np.exp(d.mean_nll), rtol=1e-12), f"{f}: pppl != exp(mean_nll)"
            assert (d.tokens.map(len) == d.n_tokens).all() and (d.nll.map(len) == d.n_tokens).all(), f"{f}: lengths"
            assert d.doc_id.is_unique, f"{f}: duplicate doc_id"
            frames.append(d.drop(columns=["tokens", "nll"]).assign(domain=domain, scorer=scorer))
    scores = pd.concat(frames, ignore_index=True)
    checks["files"] = int(sum(len(v) for v in files.values()))
    checks["schema_lag_pppl_lengths"] = "ok"

    # A document scored by the corpus scorer and by the pair scorer (same checkpoint, same kernel) has one score
    both = scores[scores.scorer == "corpus"].merge(scores[scores.scorer == "pairs"], on=["domain", "doc_id"],
                                                   suffixes=("_corpus", "_pairs"))
    checks["docs_scored_by_two_scorers"] = int(len(both))
    checks["max_abs_diff_corpus_vs_pairs_mean_nll"] = float((both.mean_nll_corpus - both.mean_nll_pairs).abs().max())
    assert checks["max_abs_diff_corpus_vs_pairs_mean_nll"] == 0.0

    # Reload one checkpoint and re-score one document directly with the kernel
    import torch
    from scitech.chains import chain_dir
    from scoring import kernel as K
    from scoring.model_manager import AnnualMLMManager
    doc = pd.read_parquet(EX / "patent_filing/patents_1978.parquet").iloc[5]
    mgr = AnnualMLMManager(str(chain_dir("Pat_BERT_filing", ckpt)), torch.device("cpu"), "Pat_BERT_filing")
    used = mgr.load_year(1977, allow_previous=False)
    row = K.score_row(doc.patent_id, doc.abstract, 1978, used, mgr.model, mgr.tokenizer, torch.device("cpu"), 32)
    stored = scores[(scores.scorer == "corpus") & (scores.doc_id == doc.patent_id)].iloc[0]
    checks["rescore_doc"] = str(doc.patent_id)
    checks["rescore_abs_diff_mean_nll"] = abs(row["mean_nll"] - float(stored.mean_nll))
    assert checks["rescore_abs_diff_mean_nll"] < 1e-9, checks

    # Checkpoints: the paper chain's 1979 corpus has < 100 usable abstracts, so 1979 is saved unchanged
    from safetensors.numpy import load_file
    p78 = load_file(str(chain_dir("OA_BERT", ckpt) / "1978/final_model/model.safetensors"))
    p79 = load_file(str(chain_dir("OA_BERT", ckpt) / "1979/final_model/model.safetensors"))
    checks["paper_1979_equals_1978"] = bool(all(np.array_equal(p78[k], p79[k]) for k in p78))
    t78 = load_file(str(chain_dir("Pat_BERT_filing", ckpt) / "1978/final_model/model.safetensors"))
    t79 = load_file(str(chain_dir("Pat_BERT_filing", ckpt) / "1979/final_model/model.safetensors"))
    checks["patent_1979_differs_from_1978"] = bool(any(not np.array_equal(t78[k], t79[k]) for k in t78))

    scores.sort_values(["domain", "scorer", "year", "doc_id"]).to_csv(run / "example_scores.csv", index=False)
    summary = (scores.groupby(["domain", "scorer", "year", "model_year"])
                     .agg(docs=("doc_id", "size"), multi_window=("n_windows", lambda s: int((s > 1).sum())),
                          median_pppl=("pppl", "median"), mean_log_pppl=("mean_nll", "mean"))
                     .reset_index())
    print("\n" + summary.to_string(index=False))
    out = dict(timings_s=timings, checks=checks, summary=summary.to_dict("records"),
               max_steps=a.max_steps, threads=int(threads))
    (run / "summary.json").write_text(json.dumps(out, indent=2, default=float))
    print(json.dumps(checks, indent=2, default=float))
    print(f"\n-> {run / 'example_scores.csv'}\n-> {run / 'summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
