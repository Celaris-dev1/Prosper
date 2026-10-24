"""Penalty: shootouts between bot kickers and keepers through the ball flight, plus the frame, misses, keeper reach and timing."""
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
    out = tmp_path_factory.mktemp("pen") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/penalty_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_conversion_rates_follow_skill(sim):
    k = sim["kicks"]
    rate = lambda n: k[n]["goal"] / 400
    assert 0.7 <= rate("even") <= 0.92, k
    assert rate("strong_kicker") > rate("even") > rate("strong_keeper") + 0.2, k
    assert all(v["saved"] > 0 for v in k.values()) and sum(v["post"] for v in k.values()) > 0


def test_shootouts_finish(sim):
    s = sim["shootouts"]
    assert all(x["winner"] in (0, 1) for x in s)
    assert any(x["n"] < 10 for x in s) and any(x["n"] > 10 for x in s)
    assert all(x["goals"][x["winner"]] > x["goals"][1 - x["winner"]] for x in s)


def test_flight_frame_and_keeper(sim):
    r = sim["rules"]
    assert r["corner"] == "goal" and r["centre"] == "saved"
    assert r["wide"] == "miss" and r["over"] == "miss" and r["post"] and r["bar"]
    assert r["diveSave"] == "saved" and r["lateDive"] == "goal" and r["wrongWay"] == "goal"
    assert abs(r["curlLands"][0] - 1.0) < 0.2 and abs(r["curlLands"][1] - 1.0) < 0.1
    assert r["scatter"][0] < r["scatter"][1] < r["scatter"][2]


def test_shootout_rules(sim):
    r = sim["rules"]
    assert r["earlyWin"] == [0, 6] and r["sudden"] == [True, 0] and r["fiveEach"] == 1


def test_penalty_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d football penalty shootout") == "penalty_3d"
    assert gf.family_of_3d("", "be the goalkeeper and save spot kicks") == "penalty_3d"
