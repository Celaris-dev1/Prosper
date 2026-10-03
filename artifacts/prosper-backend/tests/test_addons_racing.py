"""Racing add-ons (ghost lap, item boxes) against a fake racing glue with a real three.js scene."""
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
    out = tmp_path_factory.mktemp("racing_addons") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/racing_addons_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_ghost_appears_after_the_first_lap_and_replays_the_best(sim):
    g = sim["ghost"]
    assert g["before"] is False and g["rep1"]["hasGhost"] and g["during"] is True, g
    assert g["best"] == 8 and g["improved"] == 2 and abs(g["posAt4"] - 48) <= 1, g      # the 12 s lap did not replace the 8 s one
    assert g["hiddenInCount"] and g["ignoresOthers"], g


def test_item_boxes_are_picked_up_and_used(sim):
    i = sim["items"]
    assert i["boxCount"] == 15 and i["held"] and i["taken"] == 1 and i["hiddenOne"] and i["used"] and i["afterHeld"] is None and i["boxesBack"], i
    assert i["rolls"]["back"] > i["rolls"]["front"] * 1.4, i["rolls"]


def test_recorder_ignores_junk_laps(sim):
    assert all(sim["recorder"].values()), sim["recorder"]


def test_self_tests_pass_and_missing_caps_are_reported(sim):
    assert all(t["ok"] for t in sim["selfTests"]) and all(sim["installed"]) and sim["missing"], sim["selfTests"]


def test_the_racing_family_is_in_the_catalogue_with_valid_metadata():
    cat = {a["id"]: a for a in addons.catalog("racing_3d")}
    assert set(cat) == {"ghost_lap", "item_boxes"}
    assert cat["ghost_lap"]["scales"] == ["medium", "large"] and cat["item_boxes"]["scales"] == ["large"]
    med = [a["id"] for a in addons.select("racing_3d", "medium", "", template="threejs.racing_3d.small")]
    big = [a["id"] for a in addons.select("racing_3d", "large", "", template="threejs.racing_3d.small")]
    assert "ghost_lap" in med and "item_boxes" not in med and {"ghost_lap", "item_boxes"} <= set(big)
