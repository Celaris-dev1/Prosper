"""Review a repair diff before it is accepted: did it fix the game, or fool the gate?

A repair that turns the play gate green by stubbing out the failing feature, faking the state the gate
reads, or swallowing every error is worse than a failure: it ships a broken game marked playable.
Genex reviews each diff with a `gaming` flag for the same reason. This is the cheap mechanical pass;
it looks only at what the repair added or removed.
"""
from __future__ import annotations

import os
import re
from typing import Dict, List

# Added lines that fake what the gate reads, or hide errors instead of fixing them.
_FAKE_PATTERNS = (
    (re.compile(r"window\.__(?:studio|prosper)\w*\s*=\s*\{[^}]*\bscore\s*:\s*\d", re.I), "hard-codes the state the gate reads"),
    (re.compile(r"setInterval\([^)]*(?:score|frame|tick)\w*\s*(?:\+\+|\+=)", re.I), "advances state on a timer instead of through play"),
    (re.compile(r"window\.onerror\s*=|addEventListener\(\s*['\"]error['\"]\s*,\s*\(?\w*\)?\s*=>\s*\{\s*\}", re.I), "swallows page errors"),
    (re.compile(r"console\.error\s*=\s*(?:\(\)\s*=>\s*\{\s*\}|function\s*\(\)\s*\{\s*\})", re.I), "silences console errors"),
    (re.compile(r"catch\s*(?:\(\w*\))?\s*\{\s*\}"), "empty catch hides an error"),
)
_STUB_BODY = re.compile(r"(?:function\s+\w+\s*\([^)]*\)|\w+\s*\([^)]*\)\s*)\{\s*(?:return\s*;?)?\s*\}")


def _lines(diff: str, sign: str) -> List[str]:
    return [l[1:] for l in diff.splitlines()
            if l.startswith(sign) and not l.startswith(sign * 3)]


def review(diff: str) -> Dict[str, object]:
    """{'gaming': bool, 'reasons': [...]} for one unified diff (all changed files together)."""
    if os.getenv("PROSPER_REPAIR_REVIEW", "1") == "0":
        return {"gaming": False, "reasons": []}
    added, removed = _lines(diff, "+"), _lines(diff, "-")
    reasons: List[str] = []
    blob = "\n".join(added)
    for rx, why in _FAKE_PATTERNS:
        if rx.search(blob):
            reasons.append(why)
    stubbed = [l for l in added if _STUB_BODY.search(l)]
    if len(stubbed) >= 2:
        reasons.append(f"{len(stubbed)} functions emptied to stubs")
    code_removed = [l for l in removed if l.strip() and not l.strip().startswith(("//", "*", "/*"))]
    code_added = [l for l in added if l.strip() and not l.strip().startswith(("//", "*", "/*"))]
    if len(code_removed) >= 40 and len(code_added) <= len(code_removed) // 4:
        reasons.append(f"deletes {len(code_removed)} lines of game code and adds {len(code_added)}")
    return {"gaming": bool(reasons), "reasons": reasons}
