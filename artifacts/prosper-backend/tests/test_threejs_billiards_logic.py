"""Pool: whole eight-ball games between bots through the table physics and referee, plus the foul and win rules."""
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
    out = tmp_path_factory.mktemp("bd") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/billiards_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_games_finish_and_skill_wins(sim):
    games = sim["games"]
    assert all(g["winner"] in ("pro", "rookie") and g["shots"] < 200 for g in games), games
    assert sum(g["winner"] == "pro" for g in games) >= len(games) * 0.65, games
    assert all(set(g["groups"]) == {"solids", "stripes"} for g in games if g["shots"] > 10)
    assert max(g["maxRun"] for g in games) >= 3


def test_eight_ball_rules(sim):
    r = sim["rules"]
    assert r["breakSpreads"] and r["scratch"] and r["ballInHand"] and r["early8"] and r["wrongFirst"]
    assert r["groupsFromPot"] is True


def test_pool_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "an 8-ball pool game against the computer") == "billiards_3d"
    assert gf.family_of_3d("", "3d billiards in a smoky pool hall") == "billiards_3d"
