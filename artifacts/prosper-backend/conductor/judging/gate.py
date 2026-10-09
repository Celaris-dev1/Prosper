"""Hook for the browser play gate: after a build is `playable`, look at it and record what a player sees.

The critic is shown the finished template still for the build's family (judging/refs/<family>.jpg) and scores
the eight screen principles against it; `look` is their mean (0-3). PROSPER_LOOK_GATE=gate (with the judge in gate
mode) also fails a build that works but sits below PROSPER_LOOK_BAR (default 1.75), sending the weakest principles
and the biggest fix to the repair path, at most PROSPER_LOOK_ROUNDS times per build (default 1).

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

import json
import os
import time
from pathlib import Path
from typing import Optional

from . import critic, frames

MODES = ("off", "advisory", "gate")


def mode() -> str:
    m = os.environ.get("PROSPER_JUDGE_MODE", "advisory").strip().lower()
    return m if m in MODES else "advisory"


def tree_hash(units_dir: Path) -> str:
    """sha256 over the build's own text files (path + bytes), so a review names the exact revision it saw."""
    import hashlib
    h = hashlib.sha256()
    root = Path(units_dir)
    try:
        for p in sorted(root.rglob("*")):
            rel = p.relative_to(root).as_posix()
            if p.is_file() and p.suffix.lower() in (".html", ".js", ".ts", ".json", ".css") \
                    and "node_modules" not in rel and not rel.startswith("judge_frames"):
                h.update(rel.encode())
                h.update(p.read_bytes())
    except OSError:
        return ""
    return h.hexdigest()[:16]


def judge_build(units_dir: Path, brief: str = "", out_dir: Optional[Path] = None, family: str = "") -> dict:
    """Capture frames and review them. Returns the record stored with the verdict (never raises)."""
    out = Path(out_dir) if out_dir else Path(units_dir).parent / "judge_frames" / time.strftime("%Y%m%dT%H%M%S")
    try:
        ev = frames.capture(units_dir, out, family=family)
        rv = critic.review(ev, brief, reference=critic.reference_for(family))
    except Exception as e:
        return {"measured": False, "reason": f"{type(e).__name__}: {e}"[:200], "frames_dir": str(out)}
    rec = rv.to_dict()
    rec.update(frames_dir=str(out), frames=[f["name"] for f in ev.frames], tree=tree_hash(units_dir),
               console_errors=len(ev.console_errors), page_errors=len(ev.page_errors))
    ref = Path(units_dir).parent / "reference.png"
    if ref.is_file():
        # A reference still the owner supplied: how close do the frames get, as a number (0 identical, 1 unlike).
        from . import style
        rec["style_distance"] = style.best_of([Path(out) / f["name"] for f in ev.frames
                                               if (Path(out) / f["name"]).is_file()], ref)
    return rec


def failure_detail(rec: dict) -> str:
    """The text the repair path receives: the judge's defects, worst first, verbatim."""
    lines = [f"QUALITY_REVIEW: a reviewer who played the build says it does not work. {rec.get('summary', '')}".strip()]
    lines += [f"- {d}" for d in rec.get("defects", [])]
    if rec.get("biggest", {}).get("fix"):
        lines.append(f"Biggest gap ({rec['biggest'].get('principle')}): {rec['biggest']['fix']}")
    return "\n".join(lines)[:1800]


def look_bar() -> float:
    try:
        return float(os.environ.get("PROSPER_LOOK_BAR", "1.75"))
    except ValueError:
        return 1.75


def look_detail(rec: dict) -> str:
    """What the repair path receives when a working build looks unfinished next to its template."""
    pr = rec.get("principles") or {}
    low = sorted(((k, v) for k, v in pr.items() if isinstance(v, dict) and isinstance(v.get("score"), (int, float))),
                 key=lambda kv: kv[1]["score"])[:3]
    lines = [f"LOOK_REVIEW: the game works but looks unfinished next to Prosper's template for this kind of game "
             f"(look {rec.get('look')} of 3, bar {look_bar()}). Raise the weakest areas without changing gameplay:"]
    lines += [f"- {k} {v['score']}/3: {v.get('reason', '')}" for k, v in low]
    if rec.get("biggest", {}).get("fix"):
        lines.append(f"Biggest gap ({rec['biggest'].get('principle')}): {rec['biggest']['fix']}")
    return "\n".join(lines)[:1800]


_look_rounds: dict = {}


def _append_ledger(row: dict) -> None:
    """One append-only row per review (metrics and defect text only); never raises."""
    try:
        from .lessons import ledger_path
        p = ledger_path()
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
    except Exception:
        pass


def after_play(verdict: dict, units_dir: Path, brief: str = "", family: str = "", pid: str = "") -> Optional[dict]:
    """Review a build whose play verdict is `playable`; attach the record; in gate mode fail a broken one."""
    m = mode()
    if m == "off" or verdict.get("verdict") != "playable":
        return None
    rec = judge_build(units_dir, brief, family=family)
    rec["mode"] = m
    verdict["judge"] = rec
    if pid:
        _append_ledger({"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "pid": pid, "family": family,
                        "title": brief.split(".")[0][:80], "source": "gate", "review": rec})
    if m == "gate" and rec.get("measured") and rec.get("works") is False:
        verdict["verdict"] = "game-error"
        verdict["judge_failed"] = True
        verdict["detail"] = failure_detail(rec)
        verdict["transcript"] = verdict["detail"]
    elif (m == "gate" and os.environ.get("PROSPER_LOOK_GATE", "advisory").lower() == "gate" and rec.get("measured")
          and rec.get("works") is True and isinstance(rec.get("look"), (int, float)) and rec["look"] < look_bar()):
        key = pid or str(units_dir)
        if _look_rounds.get(key, 0) < int(os.environ.get("PROSPER_LOOK_ROUNDS", "1")):
            _look_rounds[key] = _look_rounds.get(key, 0) + 1
            verdict["verdict"] = "game-error"
            verdict["look_failed"] = True
            verdict["detail"] = look_detail(rec)
            verdict["transcript"] = verdict["detail"]
    return rec
