"""
Staleness Detector — Phase 6: Learning Validation
==================================================
Extracts publication/modified dates from source metadata and computes
a freshness_score (0.0–1.0). Returns 'stale' label when score < 0.2.
"""
from __future__ import annotations
import math
import os
import re
import time
from datetime import datetime, timezone
from typing import Optional

_HALFLIFE_DAYS = float(os.getenv("PROSPER_FRESHNESS_HALFLIFE", "365"))

# Regex patterns for publication dates
_DATE_PATTERNS = [
    r"published[:\s]+(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})",
    r"updated[:\s]+(\d{1,2}[\/\-]\d{1,2}[\/\-]\d{2,4})",
    r"(\d{4})-(\d{2})-(\d{2})",      # ISO date
    r"(\w+ \d{1,2},?\s+\d{4})",       # "January 5, 2022"
]


def _parse_date(text: str) -> Optional[float]:
    """Try to extract a publication timestamp from source text."""
    for pat in _DATE_PATTERNS:
        m = re.search(pat, text[:2000], re.IGNORECASE)
        if m:
            raw = m.group(0)
            for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y", "%B %d, %Y", "%B %d %Y",
                        "%b %d, %Y", "%b %d %Y", "%Y/%m/%d"):
                try:
                    dt = datetime.strptime(raw.strip(), fmt)
                    return dt.replace(tzinfo=timezone.utc).timestamp()
                except ValueError:
                    pass
    return None


def compute(sources: list[dict]) -> tuple[float, bool]:
    """
    Compute freshness_score from source list.
    Returns (freshness_score 0-1, is_stale bool).
    """
    timestamps: list[float] = []
    for src in sources:
        content = src.get("content") or src.get("title") or ""
        ts = _parse_date(content)
        if ts:
            timestamps.append(ts)
        # Check explicit pub_date field
        if "pub_date" in src:
            try:
                timestamps.append(float(src["pub_date"]))
            except Exception:
                pass

    if not timestamps:
        return 0.7, False   # Unknown age → treat as moderately fresh

    most_recent = max(timestamps)
    age_days = max(0.0, (time.time() - most_recent) / 86400)
    _lambda = math.log(2) / _HALFLIFE_DAYS
    score = math.exp(-_lambda * age_days)
    is_stale = score < 0.2
    return round(score, 3), is_stale
