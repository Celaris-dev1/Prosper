"""Mini golf: holes parse into valid kit tiles, the ball physics behaves, and a search bot holes out on every hole."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    out = tmp_path_factory.mktemp("mg") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/minigolf_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_hole_parses_into_kit_tiles(sim):
    assert len(sim["holes"]) == 9
    for h in sim["holes"]:
        assert h["problems"] == [], h
        assert h["route"] >= 4, h


def test_a_search_bot_holes_out_on_every_hole_near_par(sim):
    for h in sim["holes"]:
        assert h["sunk"] and h["strokes"] <= h["par"] + 1, h


def test_ball_physics(sim):
    p = sim["physics"]
    assert p["softStops"] and p["wallHolds"] and p["fastLips"] and p["deterministic"]
    assert 0.2 < p["bladeShare"] < 0.4      # the windmill shuts its lane part of the time, not always


def test_minigolf_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a 3D mini golf game with windmills") == "minigolf_3d"
    assert gf.family_of_3d("minigolf_3d") == "minigolf_3d"
