"""
Phase 2 — Unified Memory Scorer
================================
Scores and ranks memory entries (crystals, skills, facts) using a
composite scoring function that weighs relevance, recency, usage
frequency, and quality signals.

Used by: memory retrieval, crystal eviction, skill ranking.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# ── Score config ────────────────────────────────────────────────────

@dataclass
class ScorerConfig:
    # Weights (must sum to 1.0)
    relevance_weight:  float = 0.40
    recency_weight:    float = 0.25
    frequency_weight:  float = 0.20
    quality_weight:    float = 0.15

    # Recency half-life in seconds (default 7 days)
    recency_half_life_s: float = 7 * 24 * 3600

    # Frequency saturation point (log scale cap)
    frequency_cap: int = 100

    def validate(self):
        total = (
            self.relevance_weight
            + self.recency_weight
            + self.frequency_weight
            + self.quality_weight
        )
        if not math.isclose(total, 1.0, abs_tol=0.01):
            raise ValueError(f"Scorer weights must sum to 1.0, got {total:.3f}")


_DEFAULT_CONFIG = ScorerConfig()


# ── Score result ────────────────────────────────────────────────────

@dataclass
class Score:
    composite: float          # 0.0 – 1.0 final score
    relevance: float          # raw cosine/keyword similarity 0–1
    recency: float            # exponential decay 0–1
    frequency: float          # log-normalised usage count 0–1
    quality: float            # heuristic quality signals 0–1
    breakdown: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, float]:
        return {
            "composite": round(self.composite, 4),
            "relevance": round(self.relevance, 4),
            "recency":   round(self.recency, 4),
            "frequency": round(self.frequency, 4),
            "quality":   round(self.quality, 4),
            **{k: round(v, 4) for k, v in self.breakdown.items()},
        }


# ── Core scorer ────────────────────────────────────────────────────

class MemoryScorer:
    """
    Computes composite scores for memory entries.

    Parameters for score():
        relevance   float  0–1  (similarity to query — provided by caller)
        entry       dict   memory entry with optional fields:
                        - created_at_s  (unix timestamp)
                        - last_accessed_s
                        - access_count
                        - quality_hints  (dict: has_code, has_examples,
                                          source_count, verified)
    """

    def __init__(self, config: Optional[ScorerConfig] = None):
        self.cfg = config or _DEFAULT_CONFIG
        self.cfg.validate()

    def score(
        self,
        relevance: float,
        entry: Optional[Dict[str, Any]] = None,
        *,
        now_s: Optional[float] = None,
    ) -> Score:
        now = now_s or time.time()
        entry = entry or {}

        recency   = self._recency_score(entry, now)
        frequency = self._frequency_score(entry)
        quality   = self._quality_score(entry)

        composite = (
            self.cfg.relevance_weight  * max(0.0, min(1.0, relevance))
            + self.cfg.recency_weight  * recency
            + self.cfg.frequency_weight * frequency
            + self.cfg.quality_weight  * quality
        )

        return Score(
            composite=round(composite, 6),
            relevance=round(relevance, 6),
            recency=round(recency, 6),
            frequency=round(frequency, 6),
            quality=round(quality, 6),
            breakdown={
                "w_relevance":  round(self.cfg.relevance_weight * relevance, 4),
                "w_recency":    round(self.cfg.recency_weight * recency, 4),
                "w_frequency":  round(self.cfg.frequency_weight * frequency, 4),
                "w_quality":    round(self.cfg.quality_weight * quality, 4),
            },
        )

    def rank(
        self,
        entries: List[Dict[str, Any]],
        relevances: List[float],
        *,
        top_k: Optional[int] = None,
        min_composite: float = 0.0,
        now_s: Optional[float] = None,
    ) -> List[Dict[str, Any]]:
        """
        Score + rank a list of memory entries.

        Returns list of dicts: {entry, score, rank} sorted descending.
        """
        assert len(entries) == len(relevances), "entries and relevances must have equal length"
        now = now_s or time.time()

        scored = []
        for i, (entry, rel) in enumerate(zip(entries, relevances)):
            s = self.score(rel, entry, now_s=now)
            if s.composite >= min_composite:
                scored.append({"entry": entry, "score": s.to_dict(), "_composite": s.composite})

        scored.sort(key=lambda x: x["_composite"], reverse=True)
        if top_k is not None:
            scored = scored[:top_k]

        for rank, item in enumerate(scored, 1):
            item["rank"] = rank
            del item["_composite"]

        return scored

    # ── Private ──────────────────────────────────────────────────

    def _recency_score(self, entry: Dict, now: float) -> float:
        """Exponential decay based on time since last access or creation."""
        ts = entry.get("last_accessed_s") or entry.get("created_at_s")
        if ts is None:
            return 0.5  # Unknown — neutral
        age_s = now - float(ts)
        if age_s <= 0:
            return 1.0
        return math.exp(-0.693 * age_s / self.cfg.recency_half_life_s)

    def _frequency_score(self, entry: Dict) -> float:
        """Log-normalised access count."""
        count = max(0, int(entry.get("access_count", 0)))
        if count == 0:
            return 0.0
        return min(1.0, math.log1p(count) / math.log1p(self.cfg.frequency_cap))

    def _quality_score(self, entry: Dict) -> float:
        """Heuristic quality signals from entry metadata."""
        hints: Dict = entry.get("quality_hints") or {}
        signals = []

        # Has structured code snippets
        if hints.get("has_code"):
            signals.append(0.85)

        # Has concrete examples
        if hints.get("has_examples"):
            signals.append(0.80)

        # Multiple sources corroborate
        src_count = int(hints.get("source_count", 1))
        if src_count >= 3:
            signals.append(0.90)
        elif src_count == 2:
            signals.append(0.70)
        else:
            signals.append(0.50)

        # Human-verified
        if hints.get("verified"):
            signals.append(1.0)

        # Content length proxy (longer → richer)
        char_count = int(hints.get("char_count", 0))
        if char_count > 2000:
            signals.append(0.80)
        elif char_count > 500:
            signals.append(0.60)
        else:
            signals.append(0.30)

        if not signals:
            return 0.5
        return sum(signals) / len(signals)


# ── Module-level singleton ─────────────────────────────────────────

_scorer: Optional[MemoryScorer] = None


def get_scorer(config: Optional[ScorerConfig] = None) -> MemoryScorer:
    global _scorer
    if _scorer is None or config is not None:
        _scorer = MemoryScorer(config)
    return _scorer


def score_entry(
    relevance: float,
    entry: Optional[Dict[str, Any]] = None,
    config: Optional[ScorerConfig] = None,
) -> Score:
    return get_scorer(config).score(relevance, entry)


def rank_entries(
    entries: List[Dict[str, Any]],
    relevances: List[float],
    *,
    top_k: Optional[int] = None,
    min_composite: float = 0.0,
    config: Optional[ScorerConfig] = None,
) -> List[Dict[str, Any]]:
    return get_scorer(config).rank(entries, relevances, top_k=top_k, min_composite=min_composite)
