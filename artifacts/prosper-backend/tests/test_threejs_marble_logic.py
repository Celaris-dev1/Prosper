"""Marble: every course has a start, a goal and a path a bot can roll to the goal in time; the physics rolls, bounces and falls."""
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
    out = tmp_path_factory.mktemp("mb") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/marble_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_course_is_well_formed(sim):
    assert len(sim["levels"]) >= 10
    for lv in sim["levels"]:
        assert lv["start"] and lv["goal"] and lv["path"] >= 5 and lv["gems"] >= 1, lv


def test_the_bot_rolls_every_course_to_the_goal_in_time(sim):
    for lv in sim["levels"]:
        assert lv["done"] and lv["falls"] == 0, lv


def test_standing_still_never_finishes(sim):
    assert not any(sim["idle"])


def test_rolling_physics(sim):
    r = sim["rolls"]
    assert r["flatSpeed"] > 2          # tilting accelerates the marble
    assert r["rampVz"] < -2            # a ramp rolls it downhill on its own
    assert r["edgeFell"]               # off the edge of a plank it falls
    assert r["bumped"] >= 1 and r["bumpVz"] > 5   # a bumper throws it back harder


def test_marble_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a super monkey ball style game") == "marble_3d"
    assert gf.family_of_3d("", "tilt maze with a rolling marble") == "marble_3d"
