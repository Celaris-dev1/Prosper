"""Ski: bot runs on every discipline through the skier physics, plus tuck, brake, skid, gate, tree and kicker rules."""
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
    out = tmp_path_factory.mktemp("sk") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/ski_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_bot_finishes_every_course_cleanly(sim):
    runs = sim["runs"]
    assert all(r["done"] for r in runs), runs
    assert sum(r["missed"] for r in runs if r["skill"] == 1) <= 1, runs
    assert sum(r["crashes"] for r in runs if r["skill"] == 1) <= 1, runs
    assert all(r["jumps"] >= 2 for r in runs if r["kind"] == "downhill")


def test_skill_is_faster(sim):
    runs = sim["runs"]
    for kind in ("slalom", "giant"):
        fast = sum(r["time"] for r in runs if r["kind"] == kind and r["skill"] == 1)
        slow = sum(r["time"] for r in runs if r["kind"] == kind and r["skill"] == 0.5)
        assert fast < slow * 0.95, (kind, fast, slow)


def test_skiing_rules(sim):
    r = sim["rules"]
    assert r["straight"]["missed"] > 8
    assert r["tuck"] > r["normal"] > r["brake"]
    assert r["skid"]["skidding"] and r["skid"]["v1"] < r["skid"]["v0"]
    assert r["tree"] is True and r["sideLanding"] is True
    assert r["kicker"]["air"] > 0.8 and r["kicker"]["maxH"] > 1.5 and r["kicker"]["crashes"] == 0


def test_ski_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a downhill skiing game through slalom gates") == "ski_3d"
    assert gf.family_of_3d("", "3d snowboard race down a mountain") == "ski_3d"
