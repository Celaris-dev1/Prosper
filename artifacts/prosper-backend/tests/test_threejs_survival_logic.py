"""Survival: seeded layout, day/night clock, and whole games (days of gathering, nights of zombies) played headless."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
three_cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(os.environ.get("TMPDIR", "/tmp")) / "prosper_three_0.170.0")


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    if not (three_cache / "node_modules" / "three").is_dir():
        pytest.skip("three.js cache missing (run conductor.skill_seeds.build_seed once)")
    out = tmp_path_factory.mktemp("sv") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/survival_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_layouts_are_clear_around_camp_spaced_and_deterministic(sim):
    for L in sim["layout"]:
        assert L["nearCamp"] == 0 and L["overlap"] == 0 and L["outside"] == 0 and L["uniqueIds"] and L["again"], L
        assert L["trees"] >= 50 and L["rocks"] >= 25, L


def test_clock_cycles_through_dawn_noon_dusk_night(sim):
    c = sim["clock"]
    assert c["dawn"]["dark"] == 0 and not c["noon"]["isNight"] and c["midnight"]["isNight"] and c["midnight"]["dark"] == 1
    assert c["nights"] == [0, 0, 1, 2] and c["monotonicDark"]


def test_doing_nothing_loses_the_first_night(sim):
    assert sim["idle"]["result"] in ("player-dead", "camp-fell") and sim["idle"]["t"] < 200


def test_a_gathering_fighting_bot_survives_all_nights_on_normal(sim):
    for r in sim["fighter"] + sim["builder"]:
        assert r["result"] == "won", r


def test_hard_is_harder(sim):
    assert sim["hard"]["result"] != "won" or sim["hard"]["camp"] < min(r["camp"] for r in sim["builder"])
