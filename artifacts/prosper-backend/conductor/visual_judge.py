"""Vision-model look judge for 3D gate screenshots (opt-in: PROSPER_VISUAL_JUDGE=1).

Scores the play-gate screenshots against a fixed rubric. Returns None when no vision provider answered; callers must treat
that as "unmeasured", never as a pass. The deterministic checks in ``visual_quality`` run first and are the gate; this adds
a second opinion with words the repair pass can use.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, Optional

from conductor.judging import vision

SYSTEM = ("You judge the visual quality of screenshots from a small generated 3D browser game. Be strict and concrete. "
          "Reply with one JSON object only.")
PROMPT = ("Game brief: {brief}\n\nScore each 0-10: lighting (readable, not flat, not black or blown out), composition (the player, "
          "the objective and the surroundings are clear), scenery (the world is filled in, not an empty plane), colour (a "
          "coherent palette with an accent), readability (HUD and objects are legible), brief_match (it looks like the brief). "
          "Then list up to 3 concrete fixes that a developer using three.js could make. JSON: "
          '{{"lighting":n,"composition":n,"scenery":n,"colour":n,"readability":n,"brief_match":n,"fixes":["..."]}}')
KEYS = ("lighting", "composition", "scenery", "colour", "readability", "brief_match")


def judge(shots: Path, brief: str = "") -> Optional[Dict[str, Any]]:
    imgs = [str(p) for p in sorted(Path(shots).glob("*.png")) if "menu" not in p.stem and "load" not in p.stem][:3]
    if not imgs:
        imgs = [str(p) for p in sorted(Path(shots).glob("*.png"))][:2]
    if not imgs:
        return None
    d = vision.parse_json(vision.ask(SYSTEM, PROMPT.format(brief=brief or "a small 3D game"), imgs))
    if not d:
        return None
    try:
        scores = {k: max(0.0, min(10.0, float(d[k]))) for k in KEYS}
    except (KeyError, TypeError, ValueError):
        return None
    fixes = [str(f) for f in (d.get("fixes") or [])][:3]
    return {"scores": scores, "score": round(sum(scores.values()) / len(KEYS) * 10), "fixes": fixes}


def enabled() -> bool:
    return os.environ.get("PROSPER_VISUAL_JUDGE", "0") == "1"
