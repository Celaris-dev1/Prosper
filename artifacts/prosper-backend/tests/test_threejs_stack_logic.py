"""Stack: precise play builds high, sloppy play misses soon, cuts conserve slab size, a far drop misses."""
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
    out = tmp_path_factory.mktemp("st") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/stack_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_perfect_play_never_shrinks_and_reaches_top_speed(sim):
    for r in sim["perfect"]:
        assert r["score"] == 400 and not r["over"] and r["cuts"] == 0 and r["minW"] == 3 and r["speed"] >= 6, r


def test_skill_matters(sim):
    good = sum(r["score"] for r in sim["good"]) / 3
    sloppy = sum(r["score"] for r in sim["sloppy"]) / 3
    assert good > 80 and sloppy < 40 and good > 3 * sloppy, (good, sloppy)
    assert all(r["over"] for r in sim["sloppy"])


def test_stack_rules(sim):
    r = sim["rules"]
    assert r["firstDrop"] == "cut" and r["conserved"] and r["topAboveBase"] and r["farMiss"]


def test_stack_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a one tap stack game like the app Stack") == "stack_3d"
    assert gf.family_of_3d("", "hyper casual tower stacker") == "stack_3d"
