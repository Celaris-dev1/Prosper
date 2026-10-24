"""Pinball: whole three-ball games by bots through the table physics, plus flipper shot, kicks, targets, lanes and save."""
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
    out = tmp_path_factory.mktemp("pb") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/pinball_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_ball_never_leaves_the_table(sim):
    assert all(g["escaped"] == 0 for g in sim["games"]), [g for g in sim["games"] if g["escaped"]]
    assert all(g["maxSpeed"] <= 95 for g in sim["games"])


def test_flipping_keeps_the_ball_alive(sim):
    games = sim["games"]
    none = [g for g in games if g["bot"] == "none"]
    assert all(g["over"] and g["t"] < 120 and g["score"] == 0 for g in none)
    for name in ("good", "ok"):
        gs = [g for g in games if g["bot"] == name]
        assert all(g["score"] > 50000 and g["t"] > 200 and g["bumpers"] > 40 for g in gs), gs
        assert sum(g["drops"] for g in gs) > 30 and sum(g["lanes"] for g in gs) > 30


def test_table_rules(sim):
    r = sim["rules"]
    assert r["flipperShot"] > 12 and r["launchTop"] > 15 and r["leftLane"]
    assert r["bumper"] and r["sling"] and r["dropBank"] == [True, True]
    assert r["mult"] == 2 and r["skill"] and r["save"] == [1, 1, True]
    assert 0.5 < r["flipGap"] < 1.0


def test_pinball_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d pinball machine with flippers and bumpers") == "pinball_3d"
