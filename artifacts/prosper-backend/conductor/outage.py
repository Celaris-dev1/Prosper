"""Provider outages are weather, not a verdict on the unit.

A 5xx, a timeout or a rate limit says nothing about the code a unit produced, so it must not spend
the unit's regeneration budget. Waiting is the remedy, on a schedule that gives a provider time to
come back (Genex: 1, 2, 5, 10, 15 minutes). A spent usage cap or a rejected key is different: no wait
fixes it, so it is never retried.
"""
from __future__ import annotations

import os
import re
from typing import Optional

BACKOFF_SECONDS = (60, 120, 300, 600, 900)
_NEVER = re.compile(r"insufficient[_ ]quota|usage (?:cap|limit)|billing|payment required|\b402\b|"
                    r"invalid api key|incorrect api key|unauthori[sz]ed|\b401\b|permission denied|credit", re.I)
_WEATHER = re.compile(r"\b5\d\d\b|\b429\b|rate limit|too many requests|timed? ?out|timeout|connection|"
                      r"unreachable|network|overloaded|temporarily|unavailable|breaker|no providers|all providers", re.I)


def classify(notes: str) -> Optional[str]:
    """'never' (retrying cannot help), 'weather' (wait it out) or None (not a provider problem)."""
    text = notes or ""
    if os.getenv("PROSPER_OUTAGE", "1") == "0":
        return None
    if _NEVER.search(text):
        return "never"
    if _WEATHER.search(text):
        return "weather"
    return None


def wait_for(n: int) -> int:
    """Seconds to wait before outage retry number n (1-based); PROSPER_OUTAGE_SCALE shrinks it for tests."""
    base = BACKOFF_SECONDS[min(max(n, 1), len(BACKOFF_SECONDS)) - 1]
    return int(base * float(os.getenv("PROSPER_OUTAGE_SCALE", "1")))


def exhausted(n: int) -> bool:
    """True once the whole schedule has been spent."""
    return n > len(BACKOFF_SECONDS)
