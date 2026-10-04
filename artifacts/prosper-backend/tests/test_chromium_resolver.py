"""The gate scripts must find a browser even when Playwright's own revision is missing (every 3D build once failed with 'Executable doesn't exist')."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

S = Path(__file__).resolve().parent.parent / "scripts"
node = shutil.which("node")


def run(env):
    r = subprocess.run([node, "-e", "console.log(JSON.stringify(require('./_chromium.cjs').exe()))"], cwd=S, capture_output=True, text=True, env={**os.environ, **env})
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


@pytest.mark.skipif(not node, reason="node not installed")
def test_env_override_wins():
    assert run({"PLAYWRIGHT_CHROMIUM_PATH": "/x/chrome"}) == {"executablePath": "/x/chrome"}


@pytest.mark.skipif(not node, reason="node not installed")
def test_every_launcher_uses_the_resolver():
    for f in ("verify-3d", "playtest-3d", "polish-3d", "polish-2d", "phaser-look", "pilot-trader", "verify-mp", "verify-godot-play"):
        assert "_chromium.cjs" in (S / f"{f}.cjs").read_text(), f


def test_not_run_gate_never_blames_a_unit():
    src = (S.parent / "conductor" / "service.py").read_text()
    i = src.index('if verdict in ("not-run", "no-run"):')
    assert 0 < src.index("return False", i) < src.index("_attribute_play_failure_to_unit(units_dir", i)     # it leaves before any culprit hunt
    assert 'verdict not in ("not-run", "no-run")' in src      # and the repair agent is skipped too
