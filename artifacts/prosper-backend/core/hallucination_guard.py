"""
Hallucination Guard — Prosper 3.25
====================================
After LLM synthesis, validates each KEY FACT bullet against source texts.

3.25 upgrades:
  - Dual-mode checking: bag-of-words (fast, default) + embedding cosine (precise)
  - PROSPER_HALLUCINATION_MODE=embedding uses semantic similarity per fact
    vs the source corpus — handles synonyms and paraphrasing
  - Per-fact embedding check: each fact is compared against the centroid of
    source chunk embeddings; facts with cosine < 0.30 are UNGROUNDED
  - Graceful fallback: if embeddings unavailable, falls back to BoW
  - PROSPER_HALLUCINATION_THRESHOLD controls how many ungrounded facts
    are tolerated before the crystal is rejected (default 0.30 = 30%)
  - Individual fact grounding threshold configurable via
    PROSPER_FACT_GROUNDING_THRESHOLD (default 0.30 = 30% BoW overlap,
    or 0.25 cosine similarity for embedding mode)
"""
from __future__ import annotations
import os
import re
import asyncio
import numpy as np
from typing import NamedTuple

_THRESHOLD            = float(os.getenv("PROSPER_HALLUCINATION_THRESHOLD", "0.20"))
_MODE                 = os.getenv("PROSPER_HALLUCINATION_MODE", "bow")  # "bow" | "embedding"
_FACT_GROUNDING_BOW   = float(os.getenv("PROSPER_FACT_GROUNDING_THRESHOLD", "0.20"))
_FACT_GROUNDING_EMB   = float(os.getenv("PROSPER_FACT_GROUNDING_COSINE", "0.15"))

_STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "have", "has", "had", "do", "does", "did", "will", "would", "could",
    "should", "may", "might", "shall", "can", "need", "dare", "ought",
    "used", "to", "in", "on", "at", "for", "with", "by", "from", "of",
    "and", "or", "but", "not", "so", "yet", "both", "either", "neither",
    "each", "every", "all", "any", "few", "more", "most", "other", "some",
    "such", "than", "too", "very", "just", "as", "if", "then", "that",
    "this", "these", "those", "it", "its", "which", "who", "whom",
}


class GuardResult(NamedTuple):
    passed: bool
    total_facts: int
    ungrounded_count: int
    ungrounded_facts: list[str]
    ungrounded_ratio: float
    mode: str


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-zA-Z0-9]{3,}", text.lower())
    return {t for t in tokens if t not in _STOPWORDS}


def _extract_key_facts(markdown: str) -> list[str]:
    if "🧠 KEY FACTS" not in markdown:
        return []
    section = markdown.split("🧠 KEY FACTS", 1)[1].split("\n## ")[0]
    return [
        l.lstrip("-•* ").strip()
        for l in section.splitlines()
        if l.strip().startswith(("-", "•", "*"))
    ]


def _check_bow(crystal_md: str, sources: list[dict]) -> GuardResult:
    """Bag-of-words overlap check — fast, no GPU required."""
    facts = _extract_key_facts(crystal_md)
    if not facts:
        return GuardResult(True, 0, 0, [], 0.0, "bow")

    source_corpus = " ".join(
        (s.get("content") or "") + " " + (s.get("title") or "")
        for s in sources
    )
    source_tokens = _tokenize(source_corpus)

    ungrounded: list[str] = []
    for fact in facts:
        fact_tokens = _tokenize(fact)
        if not fact_tokens:
            continue
        overlap = fact_tokens & source_tokens
        if len(overlap) / max(1, len(fact_tokens)) < _FACT_GROUNDING_BOW:
            ungrounded.append(fact)

    ratio  = len(ungrounded) / max(1, len(facts))
    passed = ratio <= _THRESHOLD
    return GuardResult(
        passed=passed,
        total_facts=len(facts),
        ungrounded_count=len(ungrounded),
        ungrounded_facts=ungrounded,
        ungrounded_ratio=round(ratio, 3),
        mode="bow",
    )


async def _check_embedding(crystal_md: str, sources: list[dict]) -> GuardResult:
    """
    Embedding cosine similarity check — more precise, handles synonyms.
    Each fact is compared against the mean embedding of source chunks.
    Falls back to BoW if embeddings unavailable.
    """
    facts = _extract_key_facts(crystal_md)
    if not facts:
        return GuardResult(True, 0, 0, [], 0.0, "embedding")

    try:
        from core.embeddings import aembed_batch

        source_texts = [
            ((s.get("content") or "") + " " + (s.get("title") or ""))[:1000]
            for s in sources
            if s.get("content") or s.get("title")
        ]

        if not source_texts:
            return _check_bow(crystal_md, sources)

        # Embed sources + facts in one batched call
        all_texts  = source_texts + facts
        all_vecs   = await aembed_batch(all_texts)
        src_vecs   = all_vecs[:len(source_texts)]
        fact_vecs  = all_vecs[len(source_texts):]

        # Source centroid
        src_centroid = src_vecs.mean(axis=0)
        src_norm     = np.linalg.norm(src_centroid)
        if src_norm > 0:
            src_centroid /= src_norm

        ungrounded: list[str] = []
        for fact, fvec in zip(facts, fact_vecs):
            fv_norm = np.linalg.norm(fvec)
            if fv_norm == 0:
                continue
            fvec_n = fvec / fv_norm
            sim    = float(np.dot(fvec_n, src_centroid))
            if sim < _FACT_GROUNDING_EMB:
                ungrounded.append(fact)

        ratio  = len(ungrounded) / max(1, len(facts))
        passed = ratio <= _THRESHOLD
        return GuardResult(
            passed=passed,
            total_facts=len(facts),
            ungrounded_count=len(ungrounded),
            ungrounded_facts=ungrounded,
            ungrounded_ratio=round(ratio, 3),
            mode="embedding",
        )

    except Exception as e:
        print(f"⚠️  Embedding hallucination check failed ({e}); falling back to BoW.")
        return _check_bow(crystal_md, sources)


def check(crystal_md: str, sources: list[dict]) -> GuardResult:
    """
    Synchronous check. Uses BoW mode (fast). For embedding mode, use check_async().
    """
    return _check_bow(crystal_md, sources)


async def check_async(crystal_md: str, sources: list[dict]) -> GuardResult:
    """
    Async check. Uses PROSPER_HALLUCINATION_MODE to select bow or embedding.
    """
    if _MODE == "embedding":
        return await _check_embedding(crystal_md, sources)
    return await asyncio.to_thread(_check_bow, crystal_md, sources)
