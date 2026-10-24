"""Runner: every generated row leaves a way through, a careful bot runs 1.5 km on every seed, idling crashes fast."""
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
    out = tmp_path_factory.mktemp("rn") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/runner_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_row_has_a_way_through_and_uses_every_obstacle(sim):
    assert sim["rows"]["checked"] == 4000 and sim["rows"]["blocked"] == 0
    assert set(sim["rows"]["kinds"]) == {"car", "bus", "low", "high"}


def test_a_careful_bot_survives_every_seed_at_top_speed(sim):
    for r in sim["bot"] + sim["dense"]:
        assert not r["dead"], r
    assert all(r["speed"] > 30 for r in sim["bot"])


def test_idling_crashes_quickly_and_runs_replay(sim):
    assert all(r["dead"] and r["t"] < 15 for r in sim["idle"])
    assert sim["deterministic"]


def test_runner_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3D endless runner like subway surfers") == "runner_3d"
