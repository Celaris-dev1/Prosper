"""Cooking: kitchens are reachable, the rules hold, a bot chef three-stars whole shifts, idling earns nothing."""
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
    out = tmp_path_factory.mktemp("ck") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/cooking_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_station_in_every_kitchen_is_reachable(sim):
    assert len(sim["kitchens"]) >= 3
    for k in sim["kitchens"]:
        assert k["rect"] and k["start"] and k["reach"] == k["of"], k


def test_kitchen_rules(sim):
    r = sim["rules"]
    assert r["plateHolds"] and r["rawRefused"]
    assert r["cookSeq"] == ["raw", "cooked", "burnt"]
    assert r["galleyRecipes"] == ["salad"]      # no onion crate in the galley, so no onion salad orders


def test_the_bot_chef_runs_a_good_shift_in_every_kitchen(sim):
    for s in sim["bot"]:
        assert s["served"] >= 6 and s["missed"] == 0 and s["stars"] >= 2, s


def test_idling_earns_nothing(sim):
    for s in sim["idle"]:
        assert s["served"] == 0 and s["stars"] == 0 and s["missed"] > 0, s


def test_cooking_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "an overcooked style cooking game in a busy kitchen") == "cooking_3d"
    assert gf.family_of_3d("", "run a burger restaurant as the chef") == "cooking_3d"
