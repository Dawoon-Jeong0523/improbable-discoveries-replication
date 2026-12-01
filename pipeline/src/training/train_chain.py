#!/usr/bin/env python3
"""Annual masked-language-model chains: continual pretraining on 100% of each year, no validation split.

Year t initializes from the year t-1 checkpoint (the first year, 1976, from the base model), trains one epoch on the
cohort of year t only, and is saved as

    <checkpoints_root>/<chain>/<year>/final_model/
    <checkpoints_root>/<chain>/<year>/final_tokenizer/

The optimizer, scheduler and Trainer are rebuilt every year, so warmup and linear decay restart each year. There is no
eval set: every abstract of a year is trained on, and the only per-year signal is the epoch's training loss.

    python src/training/train_chain.py patent_bert_filing --plan    # resolved plan, no training
    python src/training/train_chain.py patent_bert_filing           # train
    NB_RESUME_YEAR=auto python src/training/train_chain.py paper_bert

Chain keys (src/scitech/chains.py): paper_bert (OA_BERT), paper_scibert (OA_SciBERT), patent_bert (Pat_BERT, grant
year), patent_patbert (Pat_PatBERT, grant year), patent_bert_filing (Pat_BERT_filing), patent_patbert_filing
(Pat_PatBERT_filing).

Inputs (paths.local.yaml): training_corpora.paper_by_year (work_<year>.parquet), training_corpora.patent_filing_year
and training_corpora.patent_grant_year (patents_<year>.parquet), models.hf_cache (base models, used through HF_HOME),
models.patentbert_base_local (the BERT for Patents initialization). Output: models.checkpoints_root (or NB_OUT_ROOT).

Environment knobs: NB_START_YEAR (1976), NB_END_YEAR (2025), NB_RESUME_YEAR (auto | <year> | none), NB_OVERWRITE=1
(retrain years that already have a checkpoint), NB_KEEP_CHECKPOINTS=1 (keep the Trainer's checkpoint-* folders),
NB_OUT_ROOT (checkpoint root).
"""
from __future__ import annotations

import argparse
import gc
import inspect
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scitech.chains import CHAINS, base_model  # noqa: E402
from scitech.config import external  # noqa: E402

# ---------------------------------------------------------------------------------------
# Hyperparameters, identical for every chain
# ---------------------------------------------------------------------------------------
SHARED = dict(
    start_year=1976,
    end_year=2025,
    max_length=256,
    min_samples_per_year=100,
    mlm_prob=0.15,
    epochs=1,
    learning_rate=1e-4,
    seed=42,
)

MODELS = CHAINS


def out_root() -> str:
    return os.environ.get("NB_OUT_ROOT") or str(external("models.checkpoints_root", must_exist=False))


def paper_file(year) -> str:
    return os.path.join(str(external("training_corpora.paper_by_year")), f"work_{year}.parquet")


def patent_dir(clock: str) -> str:
    # One directory per clock, built from one utility-patent id set by build_patent_corpus.py
    return str(external({"grant": "training_corpora.patent_grant_year",
                         "filing": "training_corpora.patent_filing_year"}[clock], must_exist=False))


def chain_dir(key: str) -> str:
    return os.path.join(out_root(), MODELS[key]["chain"])


# ---------------------------------------------------------------------------------------
# Corpus loaders
# ---------------------------------------------------------------------------------------
def load_paper_year(year: int, lowercase: bool):
    """Parse publication_date and keep only rows whose derived year matches, rather than trusting the filename."""
    import pandas as pd
    path = paper_file(year)
    if not os.path.exists(path):
        print(f"[Skip] {year}: file not found -> {path}")
        return []
    df = pd.read_parquet(path, columns=["publication_date", "abstract"])
    df["publication_date"] = pd.to_datetime(df["publication_date"], errors="coerce")
    df["year"] = df["publication_date"].dt.year
    df = df[["abstract", "year"]]
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df.dropna(subset=["year", "abstract"], inplace=True)
    df.reset_index(drop=True, inplace=True)
    df["year"] = df["year"].astype(int)
    df["abstract"] = df["abstract"].astype(str)
    if lowercase:
        df["abstract"] = df["abstract"].str.lower()
    out = df.loc[df["year"] == year, "abstract"].tolist()
    del df
    gc.collect()
    return out


_PATENT_SCHEMA_CHECKED = False


def load_patent_year(year: int, lowercase: bool, clock: str = "grant"):
    """One cohort of utility patents. The file's own year IS the cohort (filing or grant year, by directory).

    Only `abstract` is read; `patent_id` is required in the schema so that the training set stays auditable."""
    global _PATENT_SCHEMA_CHECKED
    import pandas as pd
    import pyarrow.parquet as pq
    PATENT_DIR = patent_dir(clock)
    path = os.path.join(PATENT_DIR, f"patents_{year}.parquet")
    if not os.path.exists(path):
        if not os.path.isdir(PATENT_DIR):
            raise SystemExit(
                f"[ERROR] patent corpus missing: {PATENT_DIR}\n"
                f"        build it first:  python src/training/build_patent_corpus.py --clock {clock}")
        print(f"[Skip] {year}: file not found -> {path}")
        return []
    if not _PATENT_SCHEMA_CHECKED:
        names = pq.ParquetFile(path).schema_arrow.names
        assert "patent_id" in names, (
            f"{PATENT_DIR} has no patent_id column. Rebuild with build_patent_corpus.py.")
        print(f"[corpus] {PATENT_DIR}  columns={names}")
        _PATENT_SCHEMA_CHECKED = True
    df = pd.read_parquet(path, columns=["abstract"])
    df["abstract"] = df["abstract"].astype(str).str.strip()
    df = df[df["abstract"] != ""].reset_index(drop=True)
    out = df["abstract"].tolist()
    del df
    gc.collect()
    if lowercase:
        out = [t.lower() for t in out]
    return out


# ---------------------------------------------------------------------------------------
# TrainingArguments (no eval set exists, so everything that only serves evaluation is off)
# ---------------------------------------------------------------------------------------
def training_args_kwargs(output_dir: str, epochs: int, lr: float, max_steps: int | None = None) -> dict:
    import torch
    from transformers import TrainingArguments
    sig = inspect.signature(TrainingArguments.__init__).parameters

    use_cuda = torch.cuda.is_available()
    bf16_supported = False
    if use_cuda:
        try:
            bf16_supported = torch.cuda.is_bf16_supported()
        except Exception:
            bf16_supported = False

    candidate = dict(
        output_dir=output_dir,
        overwrite_output_dir=True,

        num_train_epochs=epochs,
        per_device_train_batch_size=32,
        gradient_accumulation_steps=1,

        save_strategy="epoch",
        logging_strategy="epoch",
        save_total_limit=2,
        # No eval set exists, so this must stay False; the chain continues from the LAST state.
        load_best_model_at_end=False,

        fp16=(use_cuda and not bf16_supported),
        bf16=(use_cuda and bf16_supported),

        learning_rate=lr,
        weight_decay=0.01,
        warmup_ratio=0.02,
        lr_scheduler_type="linear",
        max_grad_norm=1.0,

        report_to="none",
        dataloader_num_workers=min(8, os.cpu_count() or 1),
        group_by_length=True,
        remove_unused_columns=True,
    )
    # 100% training: evaluation is switched off
    if "eval_strategy" in sig:
        candidate["eval_strategy"] = "no"
    elif "evaluation_strategy" in sig:
        candidate["evaluation_strategy"] = "no"
    # Only for the small CPU example (--max-steps); never set for the real chains
    if max_steps is not None:
        candidate["max_steps"] = int(max_steps)
    return {k: v for k, v in candidate.items() if k in sig}


# ---------------------------------------------------------------------------------------
# Resume / guard
# ---------------------------------------------------------------------------------------
def done_years(chain: str) -> list[int]:
    if not os.path.isdir(chain):
        return []
    return sorted(int(d) for d in os.listdir(chain)
                  if d.isdigit()
                  and os.path.isdir(f"{chain}/{d}/final_model")
                  and os.path.isdir(f"{chain}/{d}/final_tokenizer"))


def auto_resume(chain: str, start_year: int) -> int:
    """First year with no finished checkpoint. The chain is strictly forward, so the first gap is the only safe
    place to continue from."""
    done = set(done_years(chain))
    y = start_year
    while y in done:
        y += 1
    return y


def drop_trainer_checkpoints(year_dir: str) -> int:
    """Remove the Trainer's `checkpoint-*` directories once final_model/ is written (they carry optimizer state,
    about three times the model size, and nothing downstream reads them). NB_KEEP_CHECKPOINTS=1 keeps them."""
    if os.environ.get("NB_KEEP_CHECKPOINTS") == "1":
        return 0
    n = 0
    for d in os.listdir(year_dir):
        p = os.path.join(year_dir, d)
        if d.startswith("checkpoint-") and os.path.isdir(p):
            shutil.rmtree(p, ignore_errors=True)
            n += 1
    return n


# ---------------------------------------------------------------------------------------
# Train
# ---------------------------------------------------------------------------------------
def train(key: str, first_year: int, end_year: int, max_steps: int | None = None) -> None:
    import torch
    from datasets import Dataset
    from transformers import (AutoTokenizer, AutoModelForMaskedLM, Trainer,
                              TrainingArguments, DataCollatorForLanguageModeling, set_seed)

    spec = MODELS[key]
    set_seed(SHARED["seed"])
    base_dir = chain_dir(key)
    os.makedirs(base_dir, exist_ok=True)

    # --- where does the model start from? ---
    if first_year == SHARED["start_year"]:
        init_model = init_tok = base_model(key)
        print(f"[Init] base model/tokenizer: {init_model}")
    else:
        prev = os.path.join(base_dir, str(first_year - 1))
        init_model = os.path.join(prev, "final_model")
        init_tok = os.path.join(prev, "final_tokenizer")
        if not os.path.isdir(init_model):
            raise SystemExit(f"[ERROR] cannot resume at {first_year}: {init_model} missing.\n"
                             f"        The chain is sequential: year {first_year} must start "
                             f"from year {first_year - 1}.")
        print(f"[Resume] year {first_year} from {first_year - 1}: {init_model}")

    kw = dict(local_files_only=True) if spec["local_only"] else {}
    tokenizer = AutoTokenizer.from_pretrained(init_tok, use_fast=True, **kw)
    model = AutoModelForMaskedLM.from_pretrained(init_model, **kw)
    if hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    print("device:", device)

    # Dynamic masking: 15% of the tokens are re-drawn as MLM targets in every batch
    collator = DataCollatorForLanguageModeling(tokenizer=tokenizer, mlm=True,
                                               mlm_probability=SHARED["mlm_prob"])

    def tokenize_fn(examples):
        return tokenizer(examples["text"], truncation=True,
                         max_length=SHARED["max_length"], return_special_tokens_mask=True)

    if spec["side"] == "paper":
        load = load_paper_year
    else:
        _clock = spec["clock"]
        load = lambda y, lc: load_patent_year(y, lc, clock=_clock)  # noqa: E731

    for year in range(first_year, end_year + 1):
        year_dir = os.path.join(base_dir, str(year))
        os.makedirs(year_dir, exist_ok=True)
        t0 = time.time()

        abstracts = load(year, spec["lowercase"])
        n = len(abstracts)
        print(f"\n=== Year {year} | abstracts: {n:,}  (100% train, no holdout) ===",
              flush=True)

        if n < SHARED["min_samples_per_year"]:
            # Save the model unchanged so the chain has no gap: year+1 still resumes from a real directory
            print(f"[Skip] fewer than {SHARED['min_samples_per_year']} samples; "
                  f"saving the current model unchanged")
            model.save_pretrained(os.path.join(year_dir, "final_model"))
            tokenizer.save_pretrained(os.path.join(year_dir, "final_tokenizer"))
            del abstracts
            gc.collect()
            continue

        train_ds = Dataset.from_dict({"text": abstracts}).map(
            tokenize_fn, batched=True, batch_size=10000,
            num_proc=min(8, os.cpu_count() or 1), remove_columns=["text"])

        args = TrainingArguments(
            **training_args_kwargs(year_dir, SHARED["epochs"], SHARED["learning_rate"], max_steps))
        trainer = Trainer(model=model, args=args, train_dataset=train_ds,
                          data_collator=collator)     # no eval_dataset: 100% training
        trainer.train()

        trainer.save_model(os.path.join(year_dir, "final_model"))
        tokenizer.save_pretrained(os.path.join(year_dir, "final_tokenizer"))
        dropped = drop_trainer_checkpoints(year_dir)

        model = trainer.model
        model.to(device)
        print(f"[Year {year}] {n:,} abstracts in {time.time() - t0:.0f}s"
              + (f", {dropped} intermediate checkpoint dir(s) removed" if dropped else ""),
              flush=True)

        del trainer, train_ds, abstracts
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()

    print("\nAll years finished.")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("model", choices=sorted(MODELS))
    ap.add_argument("--plan", action="store_true",
                    help="print the resolved plan and the overwrite report, then exit")
    ap.add_argument("--max-steps", type=int, default=None,
                    help="cap the optimizer steps per year (CPU example only; the chains train one full epoch)")
    a = ap.parse_args()

    spec = MODELS[a.model]
    chain = chain_dir(a.model)
    start, end = SHARED["start_year"], SHARED["end_year"]
    for env, name in (("NB_START_YEAR", "start"), ("NB_END_YEAR", "end")):
        raw = os.environ.get(env)
        if raw:
            if name == "start":
                start = int(raw)
            else:
                end = int(raw)

    raw = os.environ.get("NB_RESUME_YEAR", "").strip()
    if raw.lower() == "auto":
        first = auto_resume(chain, start)
        print(f"[auto] NB_RESUME_YEAR=auto -> {first}")
    elif raw and raw.lower() != "none":
        first = int(raw)
    else:
        first = start

    have = done_years(chain)
    years = list(range(first, end + 1))
    clash = [y for y in years if y in set(have)]

    print(f"model      : {a.model}  ({spec['label']}, {spec['side']})")
    print(f"base model : {spec['base_model']}"
          + ("   [local_files_only]" if spec["local_only"] else ""))
    print(f"chain dir  : {chain}")
    print("corpus     : "
          + (paper_file("<year>") if spec["side"] == "paper"
             else os.path.join(patent_dir(spec["clock"]), "patents_<year>.parquet")))
    if spec["side"] == "patent":
        print(f"             (PatentsView, {spec['clock']} year, utility only, patent_id carried)")
    print(f"lowercase  : {spec['lowercase']}")
    print("validation : NONE (100% of every year is trained on)")
    print("parameters :")
    for k in sorted(SHARED):
        print(f"    {k:<22} {SHARED[k]!r}")
    if a.max_steps is not None:
        print(f"    {'max_steps':<22} {a.max_steps!r}   (example run)")
    print(f"years to train: {first}-{end}  ({len(years)} years)")
    print(f"checkpoints present: {len(have)}" + (f"  ({have[0]}-{have[-1]})" if have else ""))

    if clash:
        rng = f"{clash[0]}-{clash[-1]}" if len(clash) > 1 else str(clash[0])
        print(f"\n*** {len(clash)} of those years already have a finished checkpoint: {rng}")
        if os.environ.get("NB_OVERWRITE") != "1":
            print("refusing to start. Continue an interrupted run with NB_RESUME_YEAR=auto,")
            print("or set NB_OVERWRITE=1 to retrain them deliberately.")
            return 3
        print("NB_OVERWRITE=1: proceeding, those checkpoints will be replaced.")

    if first > end:
        print("\nnothing to train: resume year is past end year")
        return 0
    if a.plan:
        print("\n--plan: stopping before training")
        return 0

    print(f"\n=== training {a.model}: {first}-{end}, 100% of each year ===", flush=True)
    train(a.model, first, end, a.max_steps)
    return 0


if __name__ == "__main__":
    sys.exit(main())
