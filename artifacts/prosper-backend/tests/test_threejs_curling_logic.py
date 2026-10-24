"""Curling: stone physics (draw weight, curl, sweeping, hits), the rules (hog line, free guard zone, scoring) and bot-vs-bot matches."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _run(out, *args):
    r = subprocess.run(["node", str(out), *args], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


@pytest.fixture(scope="module")
def bundle(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    out = tmp_path_factory.mktemp("cu") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/curling_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    return out


def test_stone_physics(bundle):
    r = _run(bundle, "rules")
    assert r["drawStraight"][0] == 0 and abs(r["drawStraight"][1] - 28.35) < 0.1
    assert 0.9 < r["curl"] < 1.8
    assert r["swept"][1] > 29.5 and r["swept"][0] < r["curl"]
    assert 2.0 < r["drawSpeed"] < 2.4


def test_rules(bundle):
    r = _run(bundle, "rules")
    # a straight hit on the button: the target leaves out the back, the shooter sticks
    assert [s[:2] for s in r["hit"]] == [[0, False], [1, True]] and abs(r["hit"][1][3] - 28.35) < 0.4
    assert r["hog"] == [False, True]
    assert r["guard"][0] and r["fgz"][0] and r["fgz"][1] and r["fgz"][2] == r["guard"][2]
    assert r["score"] == [[0, 2], [None, 0], [1, 1]]


def test_bot_matches_finish_and_skill_counts(bundle):
    r = _run(bundle, "skill", "6")
    assert all(x[2] in (0, 1) for x in r["res"])
    assert r["wins0"] >= 4
    assert all(h > 5 for h in r["hits"])


def test_curling_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a curling game in an ice hall") == "curling_3d"
    assert gf.family_of_3d("", "sweep the floor janitor game") != "curling_3d"
