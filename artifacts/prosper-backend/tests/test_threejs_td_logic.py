"""Tower defense: map validity, economy rules, and whole games played by a greedy bot with the real board/towers/waves."""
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
        pytest.skip("three.js cache missing (run conductor.skill_seeds.build_seed once)")
    out = tmp_path_factory.mktemp("td") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/td_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_map_has_a_contiguous_in_bounds_path_and_room_to_build(sim):
    for m in sim["maps"]:
        assert m["gaps"] == 0 and m["outside"] == 0 and m["dup"] == 0 and m["blockedOnPath"] == 0, m
        assert m["buildable"] >= 60 and m["nearPath"] >= 40, m


def test_economy_rules_hold(sim):
    for t, e in sim["economy"].items():
        assert e["sellBackBelowCost"] and e["maxLevelCostInfinite"], (t, e)
        assert e["stats"] == sorted(e["stats"]), (t, "an upgrade must not make a tower weaker")


def test_doing_nothing_loses_on_every_map(sim):
    for r in sim["idle"]:
        assert not r["won"], r


def test_a_greedy_bot_can_win_every_map_on_normal(sim):
    for r in sim["bots"]:
        assert r["won"], r


def test_normal_is_not_trivial(sim):
    assert sum(r["leaked"] for r in sim["bots"]) > 0, "a greedy bot lost no lives anywhere: the game has no tension"


def test_hard_is_harder_than_normal(sim):
    assert (not sim["hard"]["won"]) or sim["hard"]["leaked"] > min(r["leaked"] for r in sim["bots"])
