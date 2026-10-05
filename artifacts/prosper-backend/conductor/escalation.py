"""Escalate when a unit keeps failing the same way.

A check nobody can satisfy by regenerating the same way burned twelve iterations of one Genex run with
the same failure reason; after four identical reasons its loop opens a replan and changes strategy
(conductor/judging/... Docs/GENEX-ANALYSIS.md). Here the signal is the failure signature of a regenerated
unit: when the same signature repeats, the next attempt goes to the next provider on a ladder of
stronger models instead of asking the same model to try again.

Pure bookkeeping, in memory per server process. `queue.py` records each regen failure; `builder.py`
asks which provider a unit's next attempt should start on.
"""
from __future__ import annotations

import os
import re
from typing import Optional

# How many identical consecutive signatures before the first escalation (2 = the second repeat).
ESCALATE_AFTER = int(os.getenv("PROSPER_ESCALATE_AFTER", "2"))
DEFAULT_LADDER = "vyce-1,nvidia-01,mistral-01"

_TAG = re.compile(r"\b[A-Z][A-Z0-9_]{4,}(?::[A-Za-z0-9_,]+)?")
# Phrases that name the kind of defect without the identifiers that change on every regeneration.
_PHRASES = (
    "does not have", "imports", "unresolved import", "has no such file", "is not available",
    "cannot be bundled", "omits option", "not a function", "undefined", "placeholder",
    "unknown method", "invented",
)


def ladder() -> list:
    return [p.strip() for p in os.getenv("PROSPER_ESCALATION_PROVIDERS", DEFAULT_LADDER).split(",") if p.strip()]


def signature(notes: str) -> str:
    """What kind of failure this is, stable across regenerations of the same defect: the upper-case
    gate tags plus the defect phrases it mentions. Identifiers and numbers are not part of it."""
    text = notes or ""
    tags = sorted({t for t in _TAG.findall(text)})
    low = text.lower()
    phrases = [p for p in _PHRASES if p in low]
    return "|".join(tags + phrases)


class Tracker:
    """Consecutive identical failure signatures per (project, unit), and the provider each escalates to."""

    def __init__(self) -> None:
        self._last: dict = {}      # (pid, unit) -> (signature, consecutive count)
        self._level: dict = {}     # (pid, unit) -> ladder index + 1 (0 = not escalated)

    def record(self, pid: str, unit: str, notes: str) -> tuple:
        """Record one regen failure. Returns (consecutive count, escalation level 0..len(ladder))."""
        key = (pid, unit)
        sig = signature(notes)
        prev, n = self._last.get(key, ("", 0))
        n = n + 1 if sig and sig == prev else 1
        self._last[key] = (sig, n)
        lad = ladder()
        if os.getenv("PROSPER_ESCALATION", "1") != "0" and n >= ESCALATE_AFTER and lad:
            self._level[key] = min(n - ESCALATE_AFTER + 1, len(lad))
        elif n == 1:
            self._level[key] = self._level.get(key, 0)     # a different failure keeps the level reached
        return n, self._level.get(key, 0)

    def provider_for(self, pid: str, unit: str) -> Optional[str]:
        lvl = self._level.get((pid, unit), 0)
        lad = ladder()
        return lad[lvl - 1] if 0 < lvl <= len(lad) else None

    def clear(self, pid: str, unit: str) -> None:
        self._last.pop((pid, unit), None)
        self._level.pop((pid, unit), None)


TRACKER = Tracker()
