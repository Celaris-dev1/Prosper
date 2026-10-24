"""Bowling: ten-frame scoring on known games, and whole games bowled through the lane physics by bots of three skills."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    out = tmp_path_factory.mktemp("bw") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/bowling_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_scoring_rules(sim):
    s = sim["scoring"]
    assert (s["perfect"], s["spares"], s["gutter"], s["nines"], s["mixed"]) == (300, 150, 0, 90, 167)
    assert s["overPerfect"] and s["overOpen"] and not s["notOver"] and not s["tenthSpare"]
    assert s["freshAfterTenthStrike"] and not s["notFreshMid"]


def test_skill_decides_the_score(sim):
    g = sim["games"]
    assert g["pro"]["avg"] > 200 and g["pro"]["strikes"] > 5, g["pro"]
    assert 100 < g["sloppy"]["avg"] < g["pro"]["avg"] - 40, g
    assert g["straight"]["avg"] < g["sloppy"]["avg"] and g["straight"]["strikes"] < 1, g


def test_lane_physics(sim):
    r = sim["rules"]
    assert r["gutter"]["gutter"] and r["gutter"]["knocked"] == 0
    assert r["aim"]["err"] < 0.005 and r["aim"]["hooks"]


def test_bowling_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a ten pin bowling game with strikes and spares") == "bowling_3d"
    assert gf.family_of_3d("", "neon bowling alley") == "bowling_3d"
