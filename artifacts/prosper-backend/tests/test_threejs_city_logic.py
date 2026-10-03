"""Hexhaven city rules: islands over many seeds and whole cities played headless by a greedy bot against the real City module."""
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
    out = tmp_path_factory.mktemp("city") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/city_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_seed_makes_a_winnable_deterministic_island(sim):
    i = sim["islands"]
    assert i["bad"] == 0 and i["deterministic"] and i["different"] and i["minForest"] >= 10 and i["minRock"] >= 5 and i["minGrass"] >= 40, i


def test_a_sensible_player_wins_in_time_and_difficulty_orders_the_pace(sim):
    assert sim["normal"]["rate"] == 1 and 35 <= sim["normal"]["avgDay"] <= 75, sim["normal"]
    assert sim["easy"]["avgDay"] <= sim["normal"]["avgDay"] <= sim["hard"]["avgDay"], (sim["easy"], sim["normal"], sim["hard"])
    assert sim["casualHard"]["avgDay"] > sim["casualEasy"]["avgDay"]


def test_idle_or_slow_play_loses_and_a_tight_clock_loses(sim):
    assert not sim["idle"]["won"] and not sim["idleDays"]["won"], sim["idle"]
    assert sim["slow"]["rate"] <= 0.2 and sim["tight"]["rate"] == 0, (sim["slow"], sim["tight"])


def test_a_short_goal_is_quick(sim):
    assert sim["short"]["won"] and sim["short"]["day"] < 30, sim["short"]


def test_no_food_starves_the_town(sim):
    assert sim["starve"]["starving"] and sim["starve"]["after"] < sim["starve"]["before"], sim["starve"]


def test_terrain_and_occupancy_rules(sim):
    r = sim["rules"]
    assert r["houseOnGrass"] and r["lumberOnForest"], r
    assert not (r["farmOnForest"] or r["lumberOnGrass"] or r["anyOnWater"] or r["offIsland"] or r["onHub"]), r


def test_building_costs_and_demolish_refunds_and_adjacency(sim):
    assert sim["spend"]["spent"] and sim["spend"]["refunded"], sim["spend"]
    assert sim["adjacency"]["gained"] == 0.5, sim["adjacency"]


def test_save_round_trips_and_hex_maths_is_consistent(sim):
    assert sim["save"] and sim["hex"], sim
