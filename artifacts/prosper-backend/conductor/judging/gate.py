"""Hook for the browser play gate: after a build is `playable`, look at it and record what a player sees.

Modes (PROSPER_JUDGE_MODE):
  off       nothing runs.
  advisory  (default) capture + critic; the review is recorded on the verdict and as a `quality.review`
            event. Never changes the verdict. This is the shadow mode a judge runs in until its answers
            have been checked against people.
  gate      a review that measured the build and found it broken turns the verdict into `game-error`
            with the defects as the detail, so the existing repair and regen paths (quick fix, Jules,
            unit regeneration) receive them verbatim. An unmeasured review never fails a build.
"""
from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Optional

from . import critic, frames

MODES = ("off", "advisory", "gate")


def mode() -> str:
    m = os.environ.get("PROSPER_JUDGE_MODE", "advisory").strip().lower()
    return m if m in MODES else "advisory"


def judge_build(units_dir: Path, brief: str = "", out_dir: Optional[Path] = None) -> dict:
    """Capture frames and review them. Returns the record stored with the verdict (never raises)."""
    out = Path(out_dir) if out_dir else Path(units_dir).parent / "judge_frames" / time.strftime("%Y%m%dT%H%M%S")
    try:
        ev = frames.capture(units_dir, out)
        rv = critic.review(ev, brief)
    except Exception as e:
        return {"measured": False, "reason": f"{type(e).__name__}: {e}"[:200], "frames_dir": str(out)}
    rec = rv.to_dict()
    rec.update(frames_dir=str(out), frames=[f["name"] for f in ev.frames],
               console_errors=len(ev.console_errors), page_errors=len(ev.page_errors))
    return rec


def failure_detail(rec: dict) -> str:
    """The text the repair path receives: the judge's defects, worst first, verbatim."""
    lines = [f"QUALITY_REVIEW: a reviewer who played the build says it does not work. {rec.get('summary', '')}".strip()]
    lines += [f"- {d}" for d in rec.get("defects", [])]
    if rec.get("biggest", {}).get("fix"):
        lines.append(f"Biggest gap ({rec['biggest'].get('principle')}): {rec['biggest']['fix']}")
    return "\n".join(lines)[:1800]


def after_play(verdict: dict, units_dir: Path, brief: str = "") -> Optional[dict]:
    """Review a build whose play verdict is `playable`; attach the record; in gate mode fail a broken one."""
    m = mode()
    if m == "off" or verdict.get("verdict") != "playable":
        return None
    rec = judge_build(units_dir, brief)
    rec["mode"] = m
    verdict["judge"] = rec
    if m == "gate" and rec.get("measured") and rec.get("works") is False:
        verdict["verdict"] = "game-error"
        verdict["judge_failed"] = True
        verdict["detail"] = failure_detail(rec)
        verdict["transcript"] = verdict["detail"]
    return rec
