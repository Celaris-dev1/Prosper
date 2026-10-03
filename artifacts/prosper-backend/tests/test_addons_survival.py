"""Survival add-ons (supply drops, blood moon) against a fake survival glue with a real three.js scene."""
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
    out = tmp_path_factory.mktemp("survival_addons") / "sim.mjs"
    env = dict(os.environ, NODE_PATH=str(three_cache / "node_modules"))
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/survival_addons_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, env=env, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_a_crate_lands_each_dawn_pays_out_when_reached_and_expires_at_dusk(sim):
    d = sim["drops"]
    assert d["c1"] and d["objs"] == 1 and d["notYet"] == 0, d
    assert d["wood"] == 8 and d["stone"] == 4 and d["claimed"] == 1 and d["gone"], d       # day 1: 6 + 2 wood, 3 + 1 stone
    assert d["c2wood"] == 10 and d["expired"] == 1 and d["scene"] == 0, d


def test_every_third_night_is_a_bigger_faster_horde_and_pays_when_survived(sim):
    m = sim["moon"]
    for r in m["res"]:
        moon = r["n"] % 3 == 0
        assert r["active"] == moon and r["plan"] == (15 if moon else 10) and abs(r["speed"] - (3.9 if moon else 3)) < 1e-9, r
    assert m["rep"]["moons"] == 3 and m["rep"]["survived"] == 2 and m["score"] == 500 and m["diedNoBonus"], m


def test_self_tests_and_catalogue(sim):
    assert all(t["ok"] for t in sim["selfTests"]) and all(sim["installed"]), sim["selfTests"]
    assert {a["id"] for a in addons.catalog("survival_3d")} == {"supply_drops", "blood_moon"}
    med = {a["id"] for a in addons.select("survival_3d", "medium", "", template="threejs.survival_coop_3d.small")}
    assert "supply_drops" in med and "blood_moon" not in med
