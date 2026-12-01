"""The six annual model chains: training key, scoring label, initialization, corpus and clock.

One chain is one model family trained year by year, 1976-2025. Year t starts from year t-1's weights and trains
on cohort t only; the first year starts from the base model. Checkpoints live under
``external("models.checkpoints_root") / <chain> / <year> / {final_model, final_tokenizer}``.

The manuscript's scores come from ``OA_BERT`` (papers, publication year) and ``Pat_BERT_filing`` (patents, filing
year); the other four chains are robustness chains.
"""
from __future__ import annotations

from pathlib import Path

# base_model: a Hugging Face id resolved in the local cache (models.hf_cache), or an external-input key for a local
# directory. lowercase: whether the loader lower-cases the abstracts (the patent corpus is lower-cased when built).
CHAINS = {
    "paper_bert": dict(
        label="OA_BERT", side="paper", clock="publication",
        base_model="bert-base-uncased", local_only=False,
        chain="Annual_OpenAlexBERT_base_fast", lowercase=True),
    "paper_scibert": dict(
        label="OA_SciBERT", side="paper", clock="publication",
        base_model="allenai/scibert_scivocab_uncased", local_only=False,
        chain="Annual_OpenAlexSciBERT_base_fast", lowercase=True),
    "patent_bert": dict(
        label="Pat_BERT", side="patent", clock="grant",
        base_model="bert-base-uncased", local_only=False,
        chain="Annual_PatentBERT_base_fast", lowercase=True),
    "patent_patbert": dict(
        label="Pat_PatBERT", side="patent", clock="grant",
        base_model="key:models.patentbert_base_local", local_only=True,
        chain="Annual_PatentBERT_pretrain_fast", lowercase=False),
    # The same two initializations over FILING-year cohorts; identical in every other respect, so a difference
    # between a filing chain and its grant twin is the cohorting alone.
    "patent_bert_filing": dict(
        label="Pat_BERT_filing", side="patent", clock="filing",
        base_model="bert-base-uncased", local_only=False,
        chain="Annual_PatentBERT_base_filing", lowercase=True),
    "patent_patbert_filing": dict(
        label="Pat_PatBERT_filing", side="patent", clock="filing",
        base_model="key:models.patentbert_base_local", local_only=True,
        chain="Annual_PatentBERT_pretrain_filing", lowercase=False),
}
KEY_OF_LABEL = {spec["label"]: key for key, spec in CHAINS.items()}
LABELS = list(KEY_OF_LABEL)


def spec(name: str) -> dict:
    """The chain's entry, by training key (``patent_bert_filing``) or scoring label (``Pat_BERT_filing``)."""
    return CHAINS[KEY_OF_LABEL.get(name, name)]


def chain_dir(name: str, root: str | Path | None = None) -> Path:
    """Directory of a chain's annual checkpoints (``<root>/<chain>``); root defaults to models.checkpoints_root."""
    if root is None:
        from .config import external
        root = external("models.checkpoints_root", must_exist=False)
    return Path(root) / spec(name)["chain"]


def base_model(name: str) -> str:
    """Hugging Face id or local directory of the chain's initialization."""
    b = spec(name)["base_model"]
    if b.startswith("key:"):
        from .config import external
        return str(external(b[4:]))
    return b
