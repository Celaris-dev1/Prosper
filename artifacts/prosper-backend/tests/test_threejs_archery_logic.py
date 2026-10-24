"""Archery: tours and set matches between bot archers through the arrow ballistics, plus sight marks, wind, scoring and set rules."""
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
    out = tmp_path_factory.mktemp("ar") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/archery_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_tours_rank_skill(sim):
    t = sim["tours"]
    avg = lambda b: sum(x["total"] for x in t if x["bot"] == b) / sum(1 for x in t if x["bot"] == b)
    assert 200 < avg("pro") <= 240 and avg("pro") > avg("club") + 20 > avg("novice") + 40, t


def test_matches_finish_and_favour_the_better_archer(sim):
    m = sim["matches"]
    assert all(g["winner"] in (0, 1) for g in m)
    assert sum(g["winner"] == 0 for g in m) >= 7
    assert all(max(g["sets"]) >= 6 or g["shootoff"] or g["ends"] == 5 for g in m)


def test_ballistics(sim):
    r = sim["rules"]
    assert 1.0 < r["flight70"] < 1.5
    assert r["marks"] == sorted(r["marks"]) and r["marks"][-1] > 4
    assert r["centre"] == [10, 10, 10, 10]
    assert 0.2 < abs(r["drift70"]) < 0.6 and r["aimOff"] == 10
    assert r["weakDraw"] == "ground" or r["weakDraw"] < -0.5


def test_scoring_sway_and_set_rules(sim):
    r = sim["rules"]
    assert r["rings"] == ["10X", "10X", "9", "6", "1", "0"]
    s = r["sway"]
    assert s[0] > s[1] > s[2] and s[3] > s[2] * 3 and r["breath"] == 1
    assert r["endWin"] == "2-0" and r["tie"] == "3-1" and r["shootoff"] is True and r["shootoffWinner"] == 1


def test_archery_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3d archery game with a bow and arrows and wind") == "archery_3d"
    assert gf.family_of_3d("", "olympic archery target practice") == "archery_3d"
