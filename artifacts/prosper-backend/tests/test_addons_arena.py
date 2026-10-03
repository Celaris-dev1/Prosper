"""Arena add-ons (power-ups, overdrive) against a fake arena glue with a real three.js scene."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor import addons

ROOT = Path(__file__).resolve().parents[1]
three_cache = Path(os.environ.get("PROSPER_THREE_CACHE") or Path(os.environ.get("TMPDIR", "/tmp")) / "prosper_three_0.170.0")


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    if not (three_cache / "node_modules" / "three").is_dir():
        pytest.skip("three.js cache missing (run conductor.skill_seeds.build_seed once)")
    out = tmp_path_factory.mktemp("arena_addons") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/arena_addons_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_drops_are_capped_collected_and_apply(sim):
    d = sim["drops"]
    assert d["dropped"] == 3 and d["floorCap"] == 3, d                 # six kills at 100% chance, but never more than three on the floor
    assert d["collected"] == 3 and d["left"] == 0 and d["healedOrMods"], d


def test_timed_effects_use_the_modifier_api_and_pickups_fade_and_wait_while_paused(sim):
    assert sim["expiry"]["fast"] == pytest.approx(0.1) and sim["expiry"]["normal"] == pytest.approx(0.2), sim["expiry"]
    assert sim["fade"] == {"onFloor": 0, "scene": 0}, sim["fade"]
    assert sim["paused"]["collected"] == 0


def test_overdrive_triggers_after_a_streak_stacks_and_ends(sim):
    o = sim["overdrive"]
    assert o["active"] and o["starts"] == 1 and o["toast"], o
    assert o["cd"] == pytest.approx(0.1) and o["shots"] == 2, o
    assert o["stacked"]["cd"] == pytest.approx(0.05) and o["stacked"]["shots"] == 4, o["stacked"]      # overdrive x rapid, 1 + 1 + 2 barrels
    assert not o["after"] and o["modsLeft"] == ["power_rapid", "power_triple"], o
    assert o["reset"] == {"mods": 0, "streak": 0}, o


def test_self_tests_and_catalogue(sim):
    assert all(t["ok"] for t in sim["selfTests"]) and all(sim["installed"]), sim["selfTests"]
    assert {a["id"] for a in addons.catalog("arena_3d")} == {"power_ups", "overdrive"}
    med = {a["id"] for a in addons.select("arena_3d", "medium", "", template="threejs.arena_3d.small")}
    big = {a["id"] for a in addons.select("arena_3d", "large", "", template="threejs.arena_3d.small")}
    assert "power_ups" in med and "overdrive" not in med and {"power_ups", "overdrive"} <= big
