"""
Financial-domain sentiment scoring using FinBERT.

Model: ProsusAI/finbert (HuggingFace)
Labels: positive | negative | neutral

Usage:
    label, score = score_text("Apple beats earnings expectations by 15%")
    # → ("positive", 0.97)

Note: The model is lazy-loaded on first call (~1-2 GB download once).
      It is cached in ~/.cache/huggingface by default.
"""
from __future__ import annotations
from functools import lru_cache
from loguru import logger


@lru_cache(maxsize=1)
def _get_pipeline():
    """Load FinBERT pipeline once and cache it."""
    logger.info("Loading FinBERT sentiment model (ProsusAI/finbert)...")
    from transformers import pipeline
    return pipeline(
        task="text-classification",
        model="ProsusAI/finbert",
        tokenizer="ProsusAI/finbert",
        top_k=1,
    )


def score_text(text: str) -> tuple[str, float]:
    """
    Score a piece of financial text.

    Returns:
        (label, score)  e.g. ("positive", 0.94)
    """
    text = text[:512]   # FinBERT max token length
    pipe = _get_pipeline()
    result = pipe(text)[0][0]     # top-1 result
    return result["label"].lower(), float(result["score"])
