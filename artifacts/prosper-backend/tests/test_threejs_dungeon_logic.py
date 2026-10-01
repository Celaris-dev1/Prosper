"""Dungeon generator: connectivity, determinism, spawn validity (180 generated floors)."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
three_cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(os.environ.get("TMPDIR", "/tmp")) / "prosper_three_0.170.0")


def _bundle(entry: str, tmp: Path) -> dict:
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    out = tmp / "t.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / entry), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"],
                   check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def gen(tmp_path_factory):
    return _bundle("tests/js/dungeon_gen.mjs", tmp_path_factory.mktemp("g"))


def test_every_floor_is_one_connected_space(gen):
    for r in gen["runs"]:
        assert r["reachable"] == r["total"], r                       # nothing is walled off from the start room
        assert r["rooms"] >= 5, r


def test_exit_and_key_are_reachable_and_not_the_start(gen):
    for r in gen["runs"]:
        assert r["exitDist"] > 8 and r["keyDist"] > 0, r


def test_all_spawns_are_on_reachable_floor(gen):
    assert all(r["unreachableSpawns"] == 0 for r in gen["runs"])


def test_the_map_never_touches_the_border_so_walls_can_close_it(gen):
    assert not any(r["border"] for r in gen["runs"])


def test_same_seed_same_dungeon_different_seed_different_dungeon(gen):
    assert gen["deterministic"] and gen["differs"]


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    return _bundle("tests/js/dungeon_sim.mjs", tmp_path_factory.mktemp("s"))


def test_a_bot_finishes_floors_with_the_real_combat(sim):
    for p in sim["plays"]:
        assert p.get("done"), p


def test_the_hero_never_ends_up_inside_a_wall(sim):
    assert sim["wall"]["inside"] == 0


def test_an_orc_out_of_sight_still_reaches_the_hero_through_the_corridors(sim):
    assert sim["chase"]["hurt"] or sim["chase"]["closest"] < 2.5, sim["chase"]
