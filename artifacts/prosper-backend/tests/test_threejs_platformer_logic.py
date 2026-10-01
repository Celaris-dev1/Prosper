"""Platformer levels: static reachability proof plus a bot that plays them with the real Level and Hero physics."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
three_cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(os.environ.get("TMPDIR", "/tmp")) / "prosper_three_0.170.0")


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    if not (three_cache / "node_modules" / "three").is_dir():
        pytest.skip("three.js cache missing (run conductor.skill_seeds.build_seed once)")
    out = tmp_path_factory.mktemp("sim") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/platformer_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_jump_in_every_level_is_reachable(sim):
    for lv in sim["static"]:
        assert lv["unreachable"] == [], f"{lv['name']}: platforms {lv['unreachable']} cannot be reached from the one before"


def test_the_checker_rejects_an_impossible_gap(sim):
    assert sim["rejects"]["tooWide"] is True


def test_a_bot_finishes_every_level_with_the_real_physics(sim):
    for lv in sim["play"]:
        assert lv["done"] and not lv["dead"], lv
        assert lv["t"] < lv["par"] * 4, lv
