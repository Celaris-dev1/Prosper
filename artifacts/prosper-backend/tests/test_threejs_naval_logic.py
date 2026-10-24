"""Naval: islands are spaced, broadsides land, an autopilot wins most battles, an idle ship sinks, hard is harder."""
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
    out = tmp_path_factory.mktemp("nv") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/naval_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_islands_are_spaced_and_clear_of_the_start(sim):
    for i in sim["islands"]:
        assert i["n"] >= 6 and i["minGap"] >= 30 and i["nearStart"] == 0 and i["forts"] >= 1, i


def test_a_broadside_at_a_ship_abeam_hits_it(sim):
    assert sim["starboardHits"] >= 3


def test_every_battle_ends_and_the_autopilot_wins_most(sim):
    for r in sim["bot"] + sim["idle"] + sim["hard"]:
        assert r["over"] in ("won", "lost") and r["t"] < 600, r
    wins = [r for r in sim["bot"] if r["over"] == "won"]
    assert len(wins) >= 4, sim["bot"]
    assert all(r["kills"] >= r["wave"] for r in wins)
    assert all(r["ev"].get("hitFoe", 0) > 0 for r in sim["bot"])


def test_idling_sinks_and_hard_is_harder(sim):
    assert all(r["over"] == "lost" and r["kills"] == 0 and r["t"] < 120 for r in sim["idle"])
    normal = sum(r["over"] == "won" for r in sim["bot"][:3])
    hard = sum(r["over"] == "won" for r in sim["hard"])
    assert hard <= normal


def test_naval_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3D pirate ship battle with cannons") == "naval_3d"
    assert gf.family_of_3d("", "naval combat on the high seas") == "naval_3d"
