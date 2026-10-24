"""Push puzzle: every vault is solvable and its solution replays through the real rules; walls, crates, pits and undo behave."""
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
    out = tmp_path_factory.mktemp("pz") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/puzzle_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_every_vault_is_solvable_and_replays(sim):
    assert len(sim["levels"]) >= 12
    for lv in sim["levels"]:
        assert lv["player"] and not lv["startSolved"], lv
        assert lv["crates"] >= lv["plates"], lv
        assert lv["solved"] and lv["replay"] and lv["len"] > 0, lv


def test_vaults_get_harder(sim):
    lens = [lv["len"] for lv in sim["levels"]]
    assert lens[0] < 5 and max(lens[-4:]) > 3 * lens[1], lens


def test_push_rules(sim):
    r = sim["rules"]
    assert r["wallBlocks"] and r["pushed"] and r["solvedAfter"] and r["undo"] and r["unsolvedAfterUndo"]
    assert r["crateAgainstWall"] and r["pitFilled"]


def test_puzzle_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a sokoban style crate pushing game") == "puzzle_3d"
    assert gf.family_of_3d("", "3d box pushing logic puzzle in a dungeon") == "puzzle_3d"
