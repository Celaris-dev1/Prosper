"""Branching story: every path walked headless against the real Story module."""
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
    out = tmp_path_factory.mktemp("story") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/story_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("d", ["easy", "normal", "hard"])
def test_every_scene_is_reachable_and_nothing_dead_ends(sim, d):
    assert sim[d]["unreached"] == [] and sim[d]["dead"] == [], sim[d]


@pytest.mark.parametrize("d", ["easy", "normal", "hard"])
def test_every_ending_can_be_reached(sim, d):
    assert set(sim[d]["endings"]) == {"end_truth", "end_solved", "end_bold", "end_cold", "end_wrong", "end_open"}, sim[d]["endings"]


def test_harder_difficulty_makes_the_best_ending_rarer(sim):
    t = [sim[d]["endings"]["end_truth"] for d in ("easy", "normal", "hard")]
    assert t[0] >= t[1] >= t[2] > 0, t


def test_the_obvious_first_or_last_choice_does_not_win(sim):
    assert sim["firstChoice"] not in (None, "end_truth") and sim["lastChoice"] not in (None, "end_truth"), sim


def test_random_play_always_finishes_and_rarely_wins(sim):
    assert sim["randomAllEnd"] and sim["randomTruthShare"] < 0.1, sim


def test_save_round_trips_and_locked_choices_are_refused(sim):
    assert sim["saveRoundTrip"] and sim["lockedChoiceRefused"], sim
