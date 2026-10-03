"""Idle-tycoon economy: whole runs played headless by bots against the real Economy module."""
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
    out = tmp_path_factory.mktemp("econ") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/econ_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_greedy_player_reaches_the_goal_in_a_sane_time(sim):
    assert sim["normal"]["won"] and 10 <= sim["normal"]["minutes"] <= 40, sim


def test_idle_or_no_clicks_never_wins(sim):
    assert not sim["idleOnly"]["won"] and not sim["noClicks"]["won"], sim


def test_cost_growth_changes_pacing_but_stays_winnable(sim):
    assert sim["cheap"]["won"] and sim["pricey"]["won"], sim
    assert sim["cheap"]["minutes"] <= sim["normal"]["minutes"] <= sim["pricey"]["minutes"], sim


def test_a_short_goal_is_faster(sim):
    assert sim["short"]["won"] and sim["short"]["minutes"] < sim["normal"]["minutes"], sim


def test_expansion_does_not_break_a_run(sim):
    assert sim["expands"]["won"] and sim["expands"]["expansions"] == 1, sim


def test_save_round_trips_and_costs_rise(sim):
    assert sim["saveRoundTrip"] and sim["costRises"], sim
