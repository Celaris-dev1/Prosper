"""
Temporal Ranker — Phase 3: Memory Coherence
============================================
Applies recency decay to retrieval results and labels stale crystals.
Decay formula: score × exp(-λ × days_since_created)
Default λ = 0.005 → half-life ≈ 139 days.
"""
from __future__ import annotations
import math
import os
import time
from typing import Any

_LAMBDA = float(os.getenv("PROSPER_RECENCY_DECAY", "0.005"))
_STALE_DAYS = float(os.getenv("PROSPER_STALE_THRESHOLD_DAYS", "365"))


def decay_score(base_score: float, created_at_ts: float) -> float:
    age_days = max(0.0, (time.time() - created_at_ts) / 86400)
    return base_score * math.exp(-_LAMBDA * age_days)


def is_stale(created_at_ts: float) -> bool:
    age_days = (time.time() - created_at_ts) / 86400
    return age_days > _STALE_DAYS


def rerank(results: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Re-score and sort a list of retrieval result dicts.
    Each result must have: 'score' (float), and optionally 'created_at' (ISO str or unix ts).
    Adds 'temporal_score' and 'stale' fields.
    """
    import datetime as dt

    def _parse_ts(val) -> float:
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            try:
                return dt.datetime.fromisoformat(val.replace("Z", "+00:00")).timestamp()
            except Exception:
                pass
        return time.time()   # unknown age → treat as fresh

    for r in results:
        ts = _parse_ts(r.get("created_at", time.time()))
        base = float(r.get("score", 0))
        r["temporal_score"] = decay_score(base, ts)
        r["stale"] = is_stale(ts)

    results.sort(key=lambda x: x["temporal_score"], reverse=True)
    return results
