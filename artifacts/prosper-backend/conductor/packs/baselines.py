"""Screenshot baselines for 3D templates: a coarse look signature per template, so a blank, black or wildly different picture is caught.

The play gate's probe returns, for each screenshot it takes, the mean luminance on a 16x9 grid. The first passing run of a template records
its signatures under ``conductor/packs/baselines/<pack id>.json``; later runs compare against them. A mean cell difference above
``THRESHOLD`` (on a 0-255 scale; run-to-run noise is at most about 12, two different games differ by 24 or more) is a changed look: either a regression, or a deliberate art change that must be re-recorded with
``python -m conductor.packs baseline <id>``. The menu frame is not compared (it orbits a camera), only frames taken in play.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

DIR = Path(__file__).with_name("baselines")
THRESHOLD = float(os.getenv("PROSPER_BASELINE_THRESHOLD", "20"))
COMPARED = ("s_enter", "g1_after_input", "s_space", "s_click_mid", "s_click_low", "s_tab_enter")   # whichever the start used, then the frame after input


def path(pid: str) -> Path:
    return DIR / f"{pid}.json"


def signature(frames: Optional[List[Dict[str, Any]]]) -> Dict[str, List[int]]:
    """{frame name: grid} for the frames that are stable enough to compare."""
    out: Dict[str, List[int]] = {}
    for f in frames or []:
        if f.get("name") in COMPARED and isinstance(f.get("sig"), list) and len(f["sig"]) == 144:
            out[f["name"]] = [int(v) for v in f["sig"]]
    return out


def distance(a: List[int], b: List[int]) -> float:
    return sum(abs(x - y) for x, y in zip(a, b)) / max(1, len(a))


def record(pid: str, frames: Optional[List[Dict[str, Any]]]) -> bool:
    sig = signature(frames)
    if "g1_after_input" not in sig:
        return False
    DIR.mkdir(exist_ok=True)
    path(pid).write_text(json.dumps({"id": pid, "at": int(time.time()), "threshold": THRESHOLD, "frames": sig}, indent=0) + "\n", encoding="utf-8")
    return True


def compare(pid: str, frames: Optional[List[Dict[str, Any]]]) -> Dict[str, Any]:
    """{"status": "none"|"ok"|"changed", "distances": {...}, "detail": str}. 'none' when no baseline has been recorded yet."""
    p = path(pid)
    if not p.is_file():
        return {"status": "none", "distances": {}, "detail": "no baseline yet"}
    base = json.loads(p.read_text(encoding="utf-8"))["frames"]
    cur = signature(frames)
    dists = {n: round(distance(cur[n], base[n]), 1) for n in cur if n in base}
    # a start frame differs by how the game was started; the frame after input is the one that is always there
    key = dists.get("g1_after_input")
    if key is None:
        return {"status": "none", "distances": dists, "detail": "no comparable frame"}
    if key > THRESHOLD:
        return {"status": "changed", "distances": dists,
                "detail": f"the picture after input differs from the recorded baseline (distance {key} > {THRESHOLD}). If this is a deliberate "
                          f"art change, re-record it with: python -m conductor.packs baseline {pid}"}
    return {"status": "ok", "distances": dists, "detail": f"look within baseline (distance {key})"}
