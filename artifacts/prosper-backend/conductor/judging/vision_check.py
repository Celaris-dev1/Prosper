"""One yes/no question about one picture, with the confidence rules the loop relies on.

A failing check flips to passing only on a "yes" at 0.7 or more; a question hedged twice below 0.5 is
retired as unanswerable; an unanswered question is never a pass.
"""
from __future__ import annotations

from typing import Optional

from . import vision

FLIP_CONFIDENCE = 0.7
STUCK_CONFIDENCE = 0.5

SYSTEM = """You answer ONE yes/no question about ONE picture of a game. You did not build it. Answer
literally from the pixels; do not infer what a game should have. If the picture does not show what
the question is about, answer "no" with low confidence and say what you see. Never score or compare.
Reply with JSON only: {"answer":"yes"|"no","confidence":0.0-1.0,"note":"one sentence"}"""


def ask(image: str, question: str) -> Optional[dict]:
    """Returns {"answer": bool, "confidence": float, "note": str} or None when unanswered."""
    data = vision.parse_json(vision.ask(SYSTEM, question, [image]))
    if not data or data.get("answer") not in ("yes", "no"):
        return None
    try:
        conf = max(0.0, min(1.0, float(data.get("confidence", 0))))
    except (TypeError, ValueError):
        conf = 0.0
    return {"answer": data["answer"] == "yes", "confidence": conf, "note": str(data.get("note", ""))[:200]}


def passes(result: Optional[dict], was_passing: bool = False) -> Optional[bool]:
    """Apply the flip rule. None = unmeasured. A check that already passed stays passed on any yes."""
    if result is None:
        return None
    if not result["answer"]:
        return False
    return True if was_passing else result["confidence"] >= FLIP_CONFIDENCE


def is_stuck(history: list) -> bool:
    """Two answers in a row under STUCK_CONFIDENCE: the judge is guessing, retire the question."""
    low = [h for h in history if h is not None and h["confidence"] < STUCK_CONFIDENCE]
    return len(history) >= 2 and len(low) >= 2 and all(h is None or h["confidence"] < STUCK_CONFIDENCE for h in history[-2:])
