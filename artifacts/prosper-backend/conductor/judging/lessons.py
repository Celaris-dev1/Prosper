"""Lessons for the next build of a game family, derived from the reviews of earlier builds.

Deterministic: no model, no guess about the future. A defect text is matched to a small set of
buckets; a bucket seen in at least REPEAT_MIN reviewed builds of the family becomes one sentence a
prompt can carry as it stands (the idea behind Genex's per-game "last time" lessons). Only reviews
that measured the build count; a build reviewed twice counts once, by its latest review.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Optional

REPEAT_MIN = 2
LIMIT = 5

# bucket id -> (defect pattern, the lesson's advice). Patterns match the critic's own sentences.
BUCKETS = {
    "error_text": (re.compile(r"\b(missing|undefined|todo|exception|nan|stack trace|test runner|placeholder (text|string))\b", re.I),
                   "an error or placeholder string was visible on screen; every string the player can see must be real game text, and a missing module must fail the build, not draw its name"),
    "placeholder_art": (re.compile(r"placeholder|stand-?in|generic (shape|icon)|flat colou?r|coloured (box|rect)|plain (box|rect)|rectangles?\b|unfinished art", re.I),
                        "shapes stood in for art; draw entities with the loaded texture keys, not add.rectangle/circle"),
    "no_state_display": (re.compile(r"no (score|lives|hud|progress|health|timer)|(score|lives|hud|progress).{0,24}(missing|absent|not (shown|visible|displayed))", re.I),
                         "no score, lives or progress was shown while playing; draw the HUD on the game screen"),
    "off_screen": (re.compile(r"off.?screen|cut off|clipped|outside (the )?(visible|view|frame)|mostly (out|outside)", re.I),
                   "the player or main objects were cut off or outside the visible area; fit the world to the canvas and spawn inside it"),
    "no_feedback": (re.compile(r"no (visible )?(reaction|feedback|response|change)|(does not|doesn.t|never) (react|respond|move|change)|frozen|static", re.I),
                    "nothing visibly reacted to input between early and late play; every input must change something on screen within a frame or two"),
    "no_goal": (re.compile(r"no (clear )?(goal|objective|instruction|win|lose|game.?over)|unclear (goal|objective)", re.I),
                "the goal and the controls were not clear in play; show an instruction line and a visible win or lose state"),
    "unreadable_text": (re.compile(r"illegible|unreadable|overlap|too small|low contrast|hard to read", re.I),
                        "text was hard to read or overlapped other elements; size it up and give it contrast"),
}


def ledger_path() -> Path:
    return Path(os.environ.get("PROSPER_JUDGE_LEDGER", "/workspace/swarm/ledger/reviews.jsonl"))


def load_rows(path: Optional[Path] = None) -> list:
    """Latest measured review per build (`pid`), in ledger order."""
    p = Path(path) if path else ledger_path()
    if not p.is_file():
        return []
    latest: dict = {}
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if (row.get("review") or {}).get("measured"):
            latest[row.get("pid") or f"row{len(latest)}"] = row
    return list(latest.values())


def derive(rows: list, family: str, limit: int = LIMIT) -> list:
    """Lesson sentences for `family`, most common first."""
    mine = [r for r in rows if (r.get("family") or "") == family]
    counts: dict = {}
    for r in mine:
        text = " ".join((r.get("review") or {}).get("defects") or [])
        for bid, (pat, _) in BUCKETS.items():
            if pat.search(text):
                counts[bid] = counts.get(bid, 0) + 1
    out = []
    for bid, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        if n >= REPEAT_MIN:
            out.append(f"In {n} of {len(mine)} reviewed {family} builds: {BUCKETS[bid][1]}.")
    return out[:limit]


def block(family: str, path: Optional[Path] = None) -> str:
    """The prompt block for a family, or "" when there is nothing to say or lessons are switched off
    (PROSPER_JUDGE_LESSONS=0)."""
    if os.environ.get("PROSPER_JUDGE_LESSONS", "1") == "0" or not family:
        return ""
    lessons = derive(load_rows(path), family)
    if not lessons:
        return ""
    return ("\n\nLAST TIME ON THIS KIND OF GAME (what reviewers who played earlier builds found; do not repeat it):\n"
            + "\n".join(f"- {l}" for l in lessons) + "\n")
