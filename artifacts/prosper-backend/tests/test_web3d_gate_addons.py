"""The 3D play gate checks add-ons and the render budget: pure verdict tests, and a real run with a deliberately broken add-on."""
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor import godot_play as gp
from conductor import web3d_play

ROOT = Path(__file__).resolve().parents[1]
SEEDS = ROOT / "conductor" / "skill_seeds"
OK = {"hook": True, "frames": [{"colors": 200}], "errors": [], "started": True, "startedBy": "enter", "bodies": 2, "responded": True, "movedBy": "w"}


def probe(**kw):
    return {**OK, **kw}


def test_a_clean_build_with_installed_addons_is_playable():
    p = probe(expectAddons=["a", "b"], addons={"report": {"a": {"installed": True}, "b": {"installed": True}}, "tests": [{"id": "a", "ok": True}]},
              render={"peakCalls": 120, "peakTriangles": 50000})
    assert gp.judge3d(p)["verdict"] == "playable"


def test_a_shipped_addon_that_never_reported_fails():
    v = gp.judge3d(probe(expectAddons=["ghost_lap"], addons={"report": {}, "tests": []}))
    assert v["verdict"] == "addon-error" and "ghost_lap" in v["detail"] and "not installed" in v["detail"]


def test_an_addon_that_failed_to_install_fails_with_the_reason():
    v = gp.judge3d(probe(expectAddons=["x"], addons={"report": {"x": {"installed": False, "error": "missing capabilities: hero"}}, "tests": []}))
    assert v["verdict"] == "addon-error" and "missing capabilities: hero" in v["detail"]


def test_a_failing_self_test_fails():
    v = gp.judge3d(probe(expectAddons=["x"], addons={"report": {"x": {"installed": True}}, "tests": [{"id": "x", "ok": False, "detail": "wrong total"}]}))
    assert v["verdict"] == "addon-error" and "wrong total" in v["detail"]


def test_an_unreadable_addon_state_fails():
    assert gp.judge3d(probe(addons={"error": "boom"}))["verdict"] == "addon-error"


def test_over_budget_is_its_own_verdict_and_names_the_limit():
    v = gp.judge3d(probe(render={"peakCalls": gp.BUDGET_CALLS + 1, "peakTriangles": 10}))
    assert v["verdict"] == "over-budget" and "draw calls" in v["detail"]
    v = gp.judge3d(probe(render={"peakCalls": 5, "peakTriangles": gp.BUDGET_TRIANGLES + 1}))
    assert v["verdict"] == "over-budget" and "triangles" in v["detail"]
    assert gp.judge3d(probe(render=None))["verdict"] == "playable"


def test_addons_are_read_from_the_generated_index(tmp_path):
    (tmp_path / "addons").mkdir()
    (tmp_path / "addons" / "index.js").write_text("import { addon as a_x } from './ghost_lap/index.js';\nimport { addon as a_y } from './perf_overlay/index.js';\nexport const ADDONS = [];\n")
    assert web3d_play.expected_addons(tmp_path) == ["ghost_lap", "perf_overlay"]
    assert web3d_play.expected_addons(tmp_path / "nothing") == []


@pytest.fixture(scope="module")
def browser_ok():
    if not shutil.which("node"):
        pytest.skip("needs node")
    r = subprocess.run(["node", "-e", "require('playwright')"], capture_output=True, env={"NODE_PATH": subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip(), "PATH": "/usr/bin:/usr/local/bin"})
    if r.returncode:
        pytest.skip("needs playwright")


def _broken_copy(tmp: Path, edit) -> Path:
    """Copy a composed seed, change one add-on's source, rebuild the bundle the way the pipeline does, return the units dir."""
    from conductor.skill_seeds import build_seed
    seed = tmp / "seed"
    shutil.copytree(SEEDS / "threejs__racing_3d__medium", seed, ignore=shutil.ignore_patterns("node_modules", "pack.json"))
    f = seed / "units" / "addons" / "ghost_lap" / "index.js"
    before = f.read_text()
    f.write_text(edit(before))
    assert f.read_text() != before, "the edit changed nothing"
    build_seed.build_threejs(seed)
    return seed / "units"


def test_real_gate_passes_the_good_build_and_fails_each_kind_of_broken_addon(tmp_path, browser_ok):
    good = web3d_play.check(SEEDS / "threejs__racing_3d__medium" / "units")
    assert good["verdict"] == "playable", good["detail"]
    assert good["probe"]["expectAddons"] == ["ghost_lap", "weather"] and good["probe"]["render"]["peakCalls"] > 0

    # 1. the add-on asks for a capability the glue never provides: it cannot install
    u1 = _broken_copy(tmp_path / "one", lambda t: t.replace("needs: ['scene', 'player', 'racePhase', 'isPlaying']", "needs: ['scene', 'player', 'racePhase', 'isPlaying', 'warpDrive']"))
    v1 = web3d_play.check(u1)
    assert v1["verdict"] == "addon-error" and "ghost_lap" in v1["detail"] and "warpDrive" in v1["detail"], v1

    # 2. the add-on installs but its own self-test fails
    u2 = _broken_copy(tmp_path / "two", lambda t: t.replace("return { ok: a && !slower && faster", "return { ok: false && a && !slower && faster"))
    v2 = web3d_play.check(u2)
    assert v2["verdict"] == "addon-error" and "self-test" in v2["detail"] and "ghost_lap" in v2["detail"], v2
