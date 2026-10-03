"""Dash Runner rules: whole courses played headless by a bot against the real Runner module."""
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
    out = tmp_path_factory.mktemp("runner") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/runner_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_obstacles_leave_time_to_react_and_come_in_variety(sim):
    for lv in sim["layouts"]:
        assert lv["minGapSec"] >= 0.7, lv
        assert len(lv["kinds"]) >= 3 and lv["count"] > 30, lv


def test_a_well_timed_run_always_exists_on_every_difficulty(sim):
    for d, r in sim["perfect"].items():
        assert r["winRate"] == 1 and r["avgLivesLost"] == 0, (d, r)


def test_doing_nothing_loses(sim):
    for r in sim["idle"]:
        assert r["over"] and not r["won"], r


def test_careless_play_does_not_clear_the_course(sim):
    assert sim["spam"]["winRate"] < 0.5, sim["spam"]
    assert sim["late"]["winRate"] < 1 or sim["late"]["avgLivesLost"] > 0, sim["late"]


def test_speed_ramps_and_physics_feel_right(sim):
    assert sim["ramp"]["late"] > sim["ramp"]["start"] * 1.3
    p = sim["physics"]
    assert 100 <= p["apex"] <= 200 and 0.55 <= p["airSec"] <= 0.9 and p["shortApex"] < p["apex"] * 0.7 and p["double"] == 2, p


def test_hits_cost_a_life_and_a_shield_absorbs_one(sim):
    assert sim["hit"]["lives"] == 2 and sim["hit"]["inv"], sim["hit"]
    assert sim["shield"] == {"lives": 1, "over": False, "shield": False}, sim["shield"]


def test_deterministic_per_seed(sim):
    assert sim["determinism"] == {"same": True, "differs": True}
