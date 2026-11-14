"""Framing tune: judge a built 3D game under a few camera framings and keep the best one.

Why: on the AA bar the camera category swung from 4 to 6.5 on one game just by pulling the chase camera back, but the
same change lowered other games. No single default fits every template, so the pipeline judges a handful of framings
per game with the same anchored vision judges the AA bar uses (scripts/aa/aa_eval.py) and bakes the winner into the
page as window.PROSPER_CAMERA, which the template runtime's cameras read (runtime/Camera.js).

Off unless PROSPER_FRAME_TUNE=1. Costs one capture and two judge calls per framing (about two minutes each).
"""
from __future__ import annotations

import json
import os
import re
import sys
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional

_AA = Path(__file__).resolve().parents[1] / "scripts" / "aa"
_LOCK = threading.Lock()          # the capture reads its framing from the environment

FRAMINGS: List[Optional[Dict[str, Any]]] = [
    None,                                        # the template's own
    {"distance": 1.35, "height": 1.25},          # pulled back: more world, smaller hero
    {"distance": 0.85, "height": 0.9, "fov": 50},  # closer: bigger, more readable hero
]


def enabled() -> bool:
    return os.getenv("PROSPER_FRAME_TUNE", "0") == "1"


def bake(units: Path, framing: Optional[Dict[str, Any]]) -> bool:
    index = Path(units) / "index.html"
    if not index.is_file():
        return False
    html = re.sub(r"<script>window\.PROSPER_CAMERA = .*?;</script>\s*", "", index.read_text(encoding="utf-8", errors="replace"))
    if framing:
        m = re.search(r"<script\b[^>]*type=\"module\"[^>]*>", html)
        if not m:
            return False
        html = html[:m.start()] + "<script>window.PROSPER_CAMERA = " + json.dumps(framing) + ";</script>\n  " + html[m.start():]
    index.write_text(html, encoding="utf-8")
    return True


def _score(r: Dict[str, Any]) -> float:
    # overall first, then the camera category, so a tie on overall goes to the better framing
    return float(r.get("score") or 0) + 0.05 * float((r.get("cats") or {}).get("camera") or 0)


def tune(units: Path, brief: str, out: Path) -> Optional[Dict[str, Any]]:
    """Judge every framing, bake the best, return {framing, scores}. None when nothing could be judged."""
    if str(_AA) not in sys.path:
        sys.path.insert(0, str(_AA))
    try:
        import aa_eval  # noqa: E402
    except Exception as e:
        print(f"[frame-tune] judge unavailable: {e}")
        return None
    bake(units, None)
    results = []
    with _LOCK:
        for i, f in enumerate(FRAMINGS):
            if f:
                os.environ["AA_CAMERA"] = json.dumps(f)
            else:
                os.environ.pop("AA_CAMERA", None)
            try:
                r = aa_eval.evaluate(Path(units), brief, Path(out) / f"framing{i}")
            except Exception as e:
                print(f"[frame-tune] framing {i}: {type(e).__name__}: {e}")
                continue
            finally:
                os.environ.pop("AA_CAMERA", None)
            if r.get("score") is not None:
                results.append((f, r))
    if not results:
        return None
    best, r = max(results, key=lambda fr: _score(fr[1]))
    bake(units, best)
    scores = [{"framing": f, "score": x.get("score"), "camera": (x.get("cats") or {}).get("camera")} for f, x in results]
    print(f"[frame-tune] {Path(units).parent.name}: kept {best} from {scores}")
    return {"framing": best, "scores": scores, "best": r.get("score")}
