"""Headless simulation of the racing template's logic (real TrackPath / Car / AIDriver / Race)."""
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
    out = tmp_path_factory.mktemp("sim") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/racing_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.mark.parametrize("track", ["oval", "twisty", "figure"])
def test_ai_drivers_finish_two_laps_on_every_track(sim, track):
    r = sim[track]
    assert r["over"] and r["phase"] == "finished", r
    assert all(r["finished"]) and all(l >= 2 for l in r["laps"]), r
    assert r["finishEvents"] == 4 and r["lapEvents"] == 8, r              # every car, every lap, exactly once
    assert r["counts"] == 3 and r["go"] == 1                              # 3, 2, 1 then GO, once each
    assert sorted(r["order"]) == ["c0", "c1", "c2", "c3"]
    assert r["time"] < 400, f"two laps took {r['time']}s of simulated time"


def test_drivers_stay_on_the_road(sim):
    for name in ("oval", "twisty", "figure"):
        r = sim[name]
        assert r["maxLat"] < 9.5, f"{name}: a car got {r['maxLat']} m from the centre line"
        assert r["offRoad"] < 12, f"{name}: {r['offRoad']} s spent on grass"


def test_no_lap_by_cutting_across_or_driving_backwards(sim):
    assert sim["cheat"]["lap"] == 0, sim["cheat"]
    assert sim["backwards"]["lap"] == 0 and sim["backwards"]["progress"] < 0, sim["backwards"]
