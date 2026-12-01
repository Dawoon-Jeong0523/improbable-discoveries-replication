"""Lazy-loading manager for the annual masked-language-model checkpoints (one model in memory at a time).

A chain directory holds <year>/final_model/ and <year>/final_tokenizer/; get_available_years() lists the years that
have both. Production scorers call load_year(t - 1, allow_previous=False): with the default allow_previous=True a
missing checkpoint would silently fall back to an older year.
"""

from __future__ import annotations

import gc
import logging
import os
from pathlib import Path

import torch
from transformers import AutoModelForMaskedLM, AutoTokenizer

logger = logging.getLogger(__name__)


def get_available_years(model_base_dir: str) -> list[int]:
    """List years that have both final_model/ and final_tokenizer/."""
    base = Path(model_base_dir)
    if not base.exists():
        return []
    return sorted([
        int(d.name)
        for d in base.iterdir()
        if d.name.isdigit()
        and (d / "final_model").exists()
        and (d / "final_tokenizer").exists()
    ])


def resolve_model_year(
    target_year: int,
    available_years: list[int],
    allow_previous: bool = True,
) -> int | None:
    """Return the model year to use (closest available year <= target)."""
    if target_year in available_years:
        return target_year
    if allow_previous:
        prev = [y for y in available_years if y <= target_year]
        return max(prev) if prev else None
    return None


class AnnualMLMManager:
    """
    Lazy-loading manager: keeps only one model in GPU memory at a time.
    Automatically unloads previous year before loading a new year.
    """

    def __init__(self, base_dir: str, device: torch.device, name: str) -> None:
        self.base_dir = base_dir
        self.device = device
        self.name = name
        self.available_years = get_available_years(base_dir)
        self.loaded_year: int | None = None
        self.model: AutoModelForMaskedLM | None = None
        self.tokenizer: AutoTokenizer | None = None

        if not self.available_years:
            raise ValueError(f"[{name}] No models found in: {base_dir}")
        logger.info("[%s] Available years: %s...%s (total=%d)",
                     name, self.available_years[:3], self.available_years[-3:],
                     len(self.available_years))

    def load_year(self, target_year: int, allow_previous: bool = True) -> int | None:
        """Load model for target_year (or closest previous). Returns resolved year."""
        resolved = resolve_model_year(target_year, self.available_years, allow_previous)
        if resolved is None:
            return None
        if self.loaded_year == resolved and self.model is not None:
            return resolved

        self.unload()

        m_dir = os.path.join(self.base_dir, str(resolved), "final_model")
        t_dir = os.path.join(self.base_dir, str(resolved), "final_tokenizer")
        logger.info("  [%s] Loading year %d (requested %d)", self.name, resolved, target_year)

        self.tokenizer = AutoTokenizer.from_pretrained(t_dir, use_fast=True)
        self.model = AutoModelForMaskedLM.from_pretrained(m_dir).to(self.device).eval()
        self.loaded_year = resolved
        return resolved

    def unload(self) -> None:
        """Free GPU memory by deleting current model and tokenizer."""
        if self.model is not None:
            del self.model
            self.model = None
        if self.tokenizer is not None:
            del self.tokenizer
            self.tokenizer = None
        self.loaded_year = None
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
