"""Turn-based RPG rules: whole runs played headless by bots against the real Battle/Run module."""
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
    out = tmp_path_factory.mktemp("rpg") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/rpg_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_sensible_party_usually_wins_on_normal(sim):
    assert 0.6 <= sim["smartNormal"] <= 1.0, sim


def test_easy_is_easier_and_hard_is_harder(sim):
    assert sim["smartEasy"] >= sim["smartNormal"] >= sim["smartHard"], sim
    assert sim["smartHard"] < 0.5, sim


def test_guarding_forever_or_only_attacking_does_not_win(sim):
    assert sim["guard"] == 0 and sim["attackOnly"] < 0.2, sim


def test_a_short_run_is_winnable_and_ends_on_the_boss(sim):
    assert sim["short"]["won"] and sim["short"]["encounter"] == 3, sim
