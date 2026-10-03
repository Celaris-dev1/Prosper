"""Brick Break rules: whole games played headless by a bot against the real Breakout module."""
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
    out = tmp_path_factory.mktemp("breakout") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/breakout_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_level_layout_is_well_formed(sim):
    for lv in sim["layouts"]:
        assert lv["widths"] and lv["ok"] and 20 <= lv["bricks"] <= 70, lv


def test_a_skilled_player_clears_every_level_at_every_difficulty_in_a_sane_time(sim):
    for d in ("normal", "easy", "hard"):
        assert sim[d]["winRate"] == 1 and 60 <= sim[d]["avgSeconds"] <= 1200, (d, sim[d])
    assert sim["oneLevel"]["winRate"] == 1 and sim["oneLevel"]["avgSeconds"] < 300


def test_a_sloppy_player_does_not_win_and_a_player_who_never_moves_loses_fast(sim):
    assert sim["sloppy"]["winRate"] == 0, sim["sloppy"]
    assert sim["noMove"]["over"] and not sim["noMove"]["won"] and sim["noMove"]["seconds"] < 60, sim["noMove"]


def test_waiting_for_the_launch_never_ends_the_game(sim):
    assert sim["noLaunch"] == {"over": False, "lives": 3, "stuck": True}, sim["noLaunch"]


def test_the_ball_never_tunnels_through_bricks_or_escapes_the_field(sim):
    assert sim["tunnel"] == {"inside": 0, "escapes": 0}, sim["tunnel"]


def test_runs_are_deterministic_per_seed(sim):
    assert sim["deterministic"]


def test_paddle_and_serve_behaviour(sim):
    assert sim["stuckFollows"] and sim["clampedPaddle"], sim
    assert sim["lostLifeResets"] == {"lives": 2, "serving": True, "balls": 1}, sim["lostLifeResets"]
    assert sim["clearsLevelAdvances"]["level"] == 1 and sim["clearsLevelAdvances"]["serving"], sim["clearsLevelAdvances"]


def test_power_ups_work_expire_and_can_be_turned_off(sim):
    assert all(sim["power"].values()), sim["power"]


def test_the_combo_builds_and_resets_on_a_paddle_hit(sim):
    assert sim["combo"]["max"] >= 2 and sim["combo"]["resets"] >= 1, sim["combo"]
