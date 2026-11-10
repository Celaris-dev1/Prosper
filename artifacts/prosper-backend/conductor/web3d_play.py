"""Play gate for 3D web games that are plain files (three.js): serve the directory, drive it with
scripts/verify-3d.cjs, and judge the reported state with the same verdicts the Godot gate uses.

    python -m conductor.web3d_play <dir with index.html> [--keep shots_dir]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from conductor import godot_play as _gp


def expected_addons(root: Path) -> list:
    """Ids of the add-ons a build ships: the imports in its generated addons/index.js."""
    idx = Path(root) / "addons" / "index.js"
    if not idx.is_file():
        return []
    import re
    return re.findall(r"from '\./([a-z0-9_]+)/index\.js'", idx.read_text(encoding="utf-8"))


def check(root: Path, keep: Optional[Path] = None) -> Dict[str, Any]:
    """Play the game; a run that reported no state at all gets one more try, because a probe that
    never saw a frame under CPU load (another build's headless engine running) says nothing about
    the game. T5 f93d21f6 failed no-boot this way and played fine by hand ten minutes later."""
    out = _check_once(root, keep)
    if out.get("verdict") == "no-state":
        print("[web3d_play] no state reported; retrying once")
        again = _check_once(root, keep)
        again["retried"] = True
        return again
    return out


def _visual_min() -> int:
    try:
        return int(os.environ.get("PROSPER_VISUAL_MIN", "70"))
    except ValueError:
        return 70


def unused_models(models: Optional[Dict[str, Any]]) -> list:
    """Shop models with a part in the game (not scenery) that the game never asked for: it drew its own from primitives."""
    if not models or models.get("used") is None:
        return []
    used = set(models.get("used") or [])
    return [m for m in (models.get("list") or []) if m.get("role") not in ("scenery", "prop", None) and m.get("name") not in used]


def _check_once(root: Path, keep: Optional[Path] = None) -> Dict[str, Any]:
    root = Path(root)
    if not (root / "index.html").is_file():
        return {"verdict": "no-canvas", "detail": f"{root} has no index.html"}
    work = Path(tempfile.mkdtemp(prefix="web3d_play_"))
    shots = Path(keep) if keep else work / "shots"
    shots.mkdir(parents=True, exist_ok=True)
    srv = _gp._serve(root)
    try:
        base = f"http://127.0.0.1:{srv.server_address[1]}"
        res = subprocess.run(["node", str(_gp.PROBE_3D), base, str(shots)], capture_output=True, text=True,
                             timeout=300, env=_gp._node_env())
    except subprocess.TimeoutExpired:
        return {"verdict": "not-run", "detail": "browser probe timed out", "shots": str(shots)}
    finally:
        srv.shutdown()
    last = (res.stdout or "").strip().splitlines()[-1:] or ["{}"]
    try:
        probe = json.loads(last[0])
        probe["expectAddons"] = expected_addons(root)
    except ValueError:
        return {"verdict": "not-run", "detail": "browser probe printed no result: " + (res.stderr or "")[-300:],
                "shots": str(shots)}
    out = _gp.judge3d(probe)
    out.update({"frames": probe.get("frames"), "console_errors": probe.get("errors"), "shots": str(shots),
                "probe": {k: probe.get(k) for k in ("scene0", "scene1", "startedBy", "movedBy", "bodies",
                                                    "response", "fps", "gameState", "live", "render", "expectAddons")}})
    out["addons"] = probe.get("addons")
    out["models"] = probe.get("models")
    try:   # advisory look score from the gate's own screenshots (not part of the verdict until calibrated on real shots)
        from conductor import visual_quality
        out["visual"] = visual_quality.score_dir(shots)
        from conductor import visual_judge
        if visual_judge.enabled():
            j = visual_judge.judge(shots, os.environ.get("PROSPER_BRIEF", ""))
            out["visual"]["vlm"] = j
            if j:
                out["visual"]["notes"] = list(out["visual"]["notes"]) + j["fixes"]
                # the vision model's opinion is the better one: the pixel score passed a bare teal plane with box cars at 98
                if j["score"] < _visual_min():
                    out["visual"]["ok"] = False
                    out["visual"]["score"] = min(out["visual"].get("score") or 100, j["score"])
    except Exception as e:
        out["visual"] = {"score": None, "ok": None, "notes": [f"visual check failed: {e}"]}
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Play a 3D web game in a headless browser.")
    ap.add_argument("root")
    ap.add_argument("--keep")
    a = ap.parse_args()
    v = check(Path(a.root).resolve(), Path(a.keep) if a.keep else None)
    print(f"WEB3D_PLAY_VERDICT: {v['verdict']}")
    print(v.get("detail", ""))
    print("probe:", json.dumps(v.get("probe")))
    if v.get("visual"):
        print("visual:", v["visual"].get("score"), "; ".join(v["visual"].get("notes") or []))
    if v.get("shots"):
        print("screenshots:", v["shots"])
    return 0 if v["verdict"] == "playable" else 1


if __name__ == "__main__":
    sys.exit(main())
