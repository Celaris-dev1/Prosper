"""Darts: 501 legs and matches by bots through the board scoring and checkout planner, plus rings, busts and double-out."""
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
    out = tmp_path_factory.mktemp("dt") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/darts_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_legs_rank_skill(sim):
    legs = sim["legs"]
    avg = lambda b, k: sum(x[k] for x in legs if x["bot"] == b) / sum(1 for x in legs if x["bot"] == b)
    assert all(x["done"] for x in legs)
    assert 75 <= avg("pro", "avg") <= 110 and avg("pro", "avg") > avg("club", "avg") + 20 > avg("pub", "avg") + 30, legs
    assert avg("pro", "darts") < 22 and avg("pub", "darts") > 35


def test_matches_finish(sim):
    m = sim["matches"]
    assert all(x["winner"] in (0, 1) and max(x["won"]) == 2 for x in m)
    assert sum(1 for x in m if x["winner"] == 0) >= 8


def test_board_and_rules(sim):
    r = sim["rules"]
    assert r["labels"] == ["BULL", "25", "T20", "D20", "S20", "MISS", "T6", "T11", "T3"]
    assert r["centres"] == ["T20", "D16", "S5", "T19", "BULL", "25", "D20", "S11"] and r["allBeds"]
    assert r["badFinish"] and r["doubleOut"] == "win" and r["leaveOne"] == ["bust", 32] and r["nineDarter"] == [True, 9]
    assert r["powerDrop"][0] < 0 == r["powerDrop"][1] < r["powerDrop"][2] and r["swayGrows"]


def test_checkout_planner(sim):
    p = sim["rules"]["plans"]
    assert p["501/3"] == "T20" and p["40/1"] == "D20" and p["36/2"] == "D18" and p["50/1"] == "BULL"
    assert p["3/2"] == "S1" and p["61/2"] == "25" and p["39/1"] == "S7"


def test_darts_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d darts game in a pub") == "darts_3d"
    assert gf.family_of_3d("", "throw at the dartboard, 501 double out") == "darts_3d"
