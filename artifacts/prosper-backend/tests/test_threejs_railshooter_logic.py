"""Rail shooter: whole stages flown by bot pilots, plus lasers, lock-on missiles, roll deflects, rings, rams and the boss."""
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
    out = tmp_path_factory.mktemp("rs") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/rail_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_skill_decides_who_clears_the_stage(sim):
    runs = sim["runs"]
    by = lambda b: [r for r in runs if r["bot"] == b]
    assert all(r["won"] and r["bossDead"] for r in by("ace")) and sum(r["won"] for r in by("pilot")) >= 3
    assert all(not r["won"] and r["shield"] == 0 and r["progress"] < 0.5 for r in by("idle"))
    assert sum(r["shield"] for r in by("ace")) > sum(r["shield"] for r in by("rookie"))
    assert all(r["kills"] > 60 and 0.15 < r["acc"] < 0.6 and r["missileKills"] > 3 for r in by("ace"))


def test_stage_script(sim):
    s = sim["rules"]["stage"]
    assert s["sorted"] and s["n"] > 60 and s["bossAt"] == 4500
    assert all(s["kinds"].get(k, 0) > 0 for k in ("ring", "rock", "fighter", "drone", "bomber", "turret", "pickup"))


def test_weapon_and_damage_rules(sim):
    r = sim["rules"]
    assert r["laserKill"] == [True, 1, True]
    assert r["lock"][0] == 3 and r["lock"][1] == 3 and r["lock"][2]
    assert r["deflect"][0] == [1, 100] and r["deflect"][1] < 100
    assert r["ring"] == [1, 58] and r["ram"][0] < 100
    assert r["boss"] == [True, True, True]


def test_rail_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "an on-rails space shooter like star fox") == "railshooter_3d"
