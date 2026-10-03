"""Survivor arena rules: whole runs played headless by a kiting bot against the real Survivors module."""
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
    out = tmp_path_factory.mktemp("survivors") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/survivors_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_kiting_bot_with_sensible_picks_wins_on_normal(sim):
    assert sim["normal"]["winRate"] >= 0.7 and sim["easy"]["winRate"] >= sim["normal"]["winRate"], (sim["normal"], sim["easy"])


def test_normal_is_not_trivial_and_hard_is_harder(sim):
    assert sim["normal"]["avgHpLeft"] < 95 or sim["normal"]["winRate"] < 1, sim["normal"]
    assert sim["hard"]["winRate"] < sim["normal"]["winRate"] or sim["hard"]["avgHpLeft"] < sim["normal"]["avgHpLeft"], (sim["hard"], sim["normal"])


def test_standing_still_loses(sim):
    for r in sim["idle"]:
        assert r["over"] and not r["won"], r
    assert sim["bad"]["winRate"] == 0, sim["bad"]


def test_level_up_pauses_the_clock_until_a_pick(sim):
    p = sim["pause"]
    assert p["offered"] == 3 and p["frozen"] and p["resumed"] and p["level"] == 2, p


def test_every_upgrade_does_what_it_says(sim):
    u = sim["upgrades"]
    assert abs(u["damage"]["dps"] - 1.3) < 1e-6 and abs(u["rate"]["dps"] - 1 / 0.83) < 1e-6 and u["multi"]["shots"] == 1
    assert u["speed"]["spd"] > 1.1 and u["vigor"]["hp"] == 30 and u["magnet"]["magnet"] > 1.5 and u["pierce"]["pierce"] == 1 and u["regen"]["regen"] > 0
    assert u["maxedNeverOffered"]


def test_it_shoots_the_nearest_enemy_and_it_drops_xp(sim):
    assert sim["targeting"] == {"killed": True, "gems": 1}


def test_deterministic_and_the_crowd_is_capped(sim):
    assert sim["determinism"] == {"same": True, "differs": True}
    assert 100 < sim["crowd"]["peak"] <= 260, sim["crowd"]
