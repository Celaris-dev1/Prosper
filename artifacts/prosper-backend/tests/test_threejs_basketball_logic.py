"""Basketball: three-point contests by bot shooters through the ball flight, plus rim, board, release errors and scoring."""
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
    out = tmp_path_factory.mktemp("bb") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/basketball_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_contests_rank_skill(sim):
    c = sim["contests"]
    avg = lambda b: sum(x["score"] for x in c if x["bot"] == b) / sum(1 for x in c if x["bot"] == b)
    assert 22 <= avg("pro") <= 30 and avg("pro") > avg("good") + 4 > avg("rookie") + 8, c
    assert sum(x["swish"] for x in c if x["bot"] == "pro") > sum(x["swish"] for x in c if x["bot"] == "rookie")
    assert sum(x["rim"] for x in c) > 0 and sum(x["board"] for x in c) > 0


def test_ball_flight_and_release(sim):
    r = sim["rules"]
    assert r["ideal"] == ["swish"] * 5
    assert not (r["short"] or r["long"] or r["early"] or r["late"] or r["wide"])
    assert r["rimBounce"] and r["boardBounce"] and r["dropIn"]
    assert len(set(r["solveSpeeds"])) == 1 and 7 < r["solveSpeeds"][0] < 11


def test_contest_scoring(sim):
    r = sim["rules"]
    assert r["perfect"] == 30 and r["clock"] is True


def test_basketball_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d basketball three-point shootout") == "basketball_3d"
    assert gf.family_of_3d("", "shoot hoops and make free throws") == "basketball_3d"
