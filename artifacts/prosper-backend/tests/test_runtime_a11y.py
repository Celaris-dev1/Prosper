"""The shared 3D runtime's accessibility preferences: precedence, persistence and a silent shake under reduced motion."""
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
        pytest.skip("three.js cache missing")
    out = tmp_path_factory.mktemp("a11y") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/a11y_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_defaults_follow_the_os_setting(sim):
    assert sim["default"] == {"reduced": False, "large": False} and sim["os"] == {"reduced": True, "large": False}


def test_precedence_is_url_then_stored_choice_then_os(sim):
    assert sim["storedBeatsOs"]["reduced"] is False and sim["urlOn"]["reduced"] is True and sim["urlOffBeatsAll"]["reduced"] is False


def test_set_persists_notifies_and_marks_the_page(sim):
    s = sim["set"]
    assert s["reduced"] and s["large"] and s["stored"] == {"reducedMotion": True, "largeText": True} and s["heard"] == 2
    assert s["classes"] == ["pr-large-text", "pr-reduce-motion"] and sim["listenerRemoved"]


def test_reduced_motion_silences_the_shake_and_normal_play_still_shakes(sim):
    assert sim["shakeSilenced"] == {"trauma": 0, "offset": [0, 0, 0]}
    assert sim["shakeWorks"]["trauma"] == 0.8 and sim["shakeWorks"]["moves"] is True and sim["existingTraumaSilenced"]
