"""Tennis: bot-vs-bot matches through the ball physics, shot solver, rules and scoring, plus scoring and call checks."""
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
    out = tmp_path_factory.mktemp("tn") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/tennis_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_matches_finish_with_real_rallies(sim):
    ms = sim["matches"]
    assert all(m["winner"] in (0, 1) and m["stuck"] == 0 for m in ms)
    assert all(3 < m["shotsPerRally"] < 25 for m in ms), [m["shotsPerRally"] for m in ms]
    assert sum(sum(m["aces"]) for m in ms) > 10 and sum(m["faults"] for m in ms) > 20 and sum(m["outs"] for m in ms) > 100


def test_skill_decides_matches(sim):
    lop = [m for m in sim["matches"] if m["a"] != m["b"]]
    wins = sum((m["winner"] == 0) == (m["a"] > m["b"]) for m in lop)
    assert wins >= len(lop) - 1, [(m["a"], m["b"], m["winner"]) for m in lop]


def test_scoring_and_calls(sim):
    r = sim["rules"]
    assert r["deuce"] == ["DEUCE", "ADV YOU", "DEUCE", "0-1", 1]
    assert r["calls"] == ["15-LOVE", "15 ALL", "30-15"]
    tb, srv, order, winner, sets = r["tiebreak"]
    assert tb and order == [srv, 1 - srv, 1 - srv, srv, srv] and winner == 0 and sets == [[3, 2]]


def test_ball_and_court_rules(sim):
    r = sim["rules"]
    assert r["solver"][0] < 0.15 and r["solver"][1]
    assert r["netStop"] and r["netHeights"] == [0.914, 1.07]
    assert r["box"] == [True, False, False, True, True, False]
    assert r["doubleFault"] == [[1, 2], "0-1", 1] and r["ace"] == [[0, "ace"]]


def test_tennis_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d tennis match at wimbledon") == "tennis_3d"
