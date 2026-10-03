"""Platformer add-ons (double jump, speedrun timer) against a fake platformer glue with a real three.js scene."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor import addons

ROOT = Path(__file__).resolve().parents[1]
three_cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(os.environ.get("TMPDIR", "/tmp")) / "prosper_three_0.170.0")


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    if not (three_cache / "node_modules" / "three").is_dir():
        pytest.skip("three.js cache missing (run conductor.skill_seeds.build_seed once)")
    out = tmp_path_factory.mktemp("platformer_addons") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/platformer_addons_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_double_jump_only_works_in_mid_air_and_refills_on_landing(sim):
    d = sim["doubleJump"]
    assert d["ground"] is False and d["a"] is True and d["v1"] == 8 and d["b"] is True and d["c"] is False, d      # two air jumps configured, the third refused
    assert d["used"] == 2 and d["refilled"] == 2 and d["coyote"] is False and d["dead"] is False and d["rings"] == 2, d


def test_speedrun_timer_keeps_the_best_time_per_level(sim):
    t = sim["timer"]
    assert abs(t["t10"] - 10) < 0.2 and abs(t["restarted"] - 5) < 0.2, t
    assert "40.50" in t["first"] and "NEW BEST" in t["first"], t
    assert "+" in t["slower"] and "NEW BEST" not in t["slower"] and "NEW BEST" in t["faster"], t
    assert t["best"] == 38 and t["stored"] == 38 and t["fmt"] == "1:15.50", t
    assert sim["noStorage"] is True


def test_self_tests_pass(sim):
    assert all(t["ok"] for t in sim["selfTests"]) and all(sim["installed"]), sim["selfTests"]


def test_the_platformer_family_is_in_the_catalogue():
    cat = {a["id"] for a in addons.catalog("platformer_3d")}
    assert cat == {"double_jump", "speedrun_timer"}
    med = {a["id"] for a in addons.select("platformer_3d", "medium", "", template="threejs.platformer_3d.small")}
    assert {"double_jump", "speedrun_timer"} <= med
