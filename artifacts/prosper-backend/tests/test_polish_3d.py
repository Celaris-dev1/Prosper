"""Phone and small-screen polish of the 3D templates: the real pages at phone sizes with touch emulation (scripts/polish-3d.cjs)."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor import godot_play as gp

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "conductor" / "skill_seeds"
# seed -> visible touch controls on a phone: the stick plus the game's own buttons (0 for the tap-on-the-board games) (arena has its own pre-runtime input and is covered by the Phase 2 refactor)
CASES = {"threejs__racing_3d__large": 4, "threejs__survival_3d__large": 5, "threejs__city_builder__large": 0}


@pytest.fixture(scope="module")
def browser_ok():
    if not shutil.which("node"):
        pytest.skip("needs node")
    r = subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, env=gp._node_env())
    if r.returncode:
        pytest.skip("needs playwright")


def run(seed: str, tmp: Path) -> dict:
    srv = gp._serve(SEEDS / seed / "units")
    try:
        r = subprocess.run(["node", str(ROOT / "scripts" / "polish-3d.cjs"), f"http://127.0.0.1:{srv.server_address[1]}", str(tmp)],
                           capture_output=True, text=True, timeout=600, env=gp._node_env())
    finally:
        srv.shutdown()
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("seed,buttons", sorted(CASES.items()))
def test_phone_sizes_start_fit_the_screen_and_have_the_right_touch_controls(seed, buttons, tmp_path, browser_ok):
    d = run(seed, tmp_path)
    assert not d.get("fatal"), d
    by = {v["view"]: v for v in d["views"]}
    assert set(by) == {"desktop", "laptop", "phone_landscape", "phone_portrait"}
    for name, v in by.items():
        assert v["booted"] and v["started"], (name, v)
        p = v["play"]
        assert not p["cut"], f"{name}: text cut off by the screen edge: {p['cut']}"
        assert not p["overlaps"], f"{name}: HUD elements overlap: {p['overlaps']}"
        assert (p["minFont"] or 99) >= 10.9, f"{name}: text smaller than 11px ({p['minFont']})"
    for name in ("phone_landscape", "phone_portrait"):
        p = by[name]["play"]
        assert p["touchControls"]
        assert p["touchButtons"] == buttons, (name, p["touchButtons"], "stick plus the template's own buttons")
        assert p["smallTouchTargets"] == 0, f"{name}: touch targets under 44px"
    for name in ("desktop", "laptop"):
        assert not by[name]["play"]["touchControls"], "no virtual pad on a mouse-and-keyboard screen"
