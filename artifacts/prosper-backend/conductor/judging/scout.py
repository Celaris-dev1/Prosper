"""Look at an existing build before working on it (the idea of Genex loop/scout.ts).

A Genex run once planned six builders from the brief alone and all six built the wrong map, because
nothing had opened the game. Prosper works on an existing build when Jules repairs one, so before the
repair brief is written a scout captures the build and reports what the player actually sees, what
already exists, and what looks wrong. Best effort: no report means the work goes in blind, never fails.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

from . import frames, vision

SYSTEM = ("You look at screenshots of a browser game that already exists. You do not judge it and you do not "
          "write code. Report only what the pictures show.")
PROMPT = """The game is meant to be: {brief}

The attached screenshots are, in order: {names}. Answer in JSON only:
{{"seen": "what the screen shows on load and during play, two sentences",
 "already": ["things that are plainly already there and must not be rebuilt"],
 "missing": ["things the brief names that the pictures do not show"],
 "risks": ["visible problems: placeholder text, empty areas, overlapping UI, a frozen scene"]}}"""


def scout(units_dir: Path, brief: str, family: str = "") -> Optional[dict]:
    """A report dict, or None when the build could not be captured or no model answered."""
    if os.getenv("PROSPER_SCOUT", "1") == "0":
        return None
    try:
        out = Path(units_dir).parent / "judge_frames" / ("scout_" + time.strftime("%Y%m%dT%H%M%S"))
        ev = frames.capture(units_dir, out, family=family)
        if not ev.measured:
            return None
        text = vision.ask(SYSTEM, PROMPT.format(brief=(brief or "a game")[:600],
                                                names=", ".join(f["name"] for f in ev.frames)), ev.paths())
        return vision.parse_json(text)
    except Exception:
        return None


def block(report: Optional[dict]) -> str:
    """The report as a brief section; empty when there is none."""
    if not report:
        return ""
    def lines(key):
        return "\n".join(f"- {x}" for x in (report.get(key) or []) if x)
    parts = ["## SCOUT REPORT (what the build looks like right now)", str(report.get("seen") or "").strip()]
    for title, key in (("Already there (do not rebuild)", "already"), ("Named in the brief but not visible", "missing"),
                       ("Visible problems", "risks")):
        body = lines(key)
        if body:
            parts.append(f"{title}:\n{body}")
    return "\n".join(p for p in parts if p) + "\n"
