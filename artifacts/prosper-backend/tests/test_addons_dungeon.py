"""Dungeon add-ons (floor modifiers, kill combo) against a fake dungeon glue."""
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor import addons

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def sim(tmp_path_factory):
    if not (shutil.which("node") and shutil.which("npx")):
        pytest.skip("needs node")
    out = tmp_path_factory.mktemp("dungeon_addons") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/dungeon_addons_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_floors_get_a_deterministic_varied_rule_after_the_first(sim):
    s = sim["sequence"]
    assert s["first"] is None and s["varied"] and s["noRepeat"] and s["seedMatters"] and s["valid"], s


def test_each_rule_does_what_it_says(sim):
    m = sim["mods"]
    assert all(v["found"] and v["toast"] for k, v in m.items() if k != "first"), m
    assert m["haste"]["speed"] == 5 and m["brittle"]["hp"] == 28 and m["haste"]["hp"] == 40
    assert m["vampiric"]["healed"] == 33 and m["bounty"]["coins"] == 70 and m["bounty"]["score"] == 350
    assert m["first"] == {"toasts": 0, "modifier": None}


def test_combo_chains_expires_and_pays_more_the_longer_it_runs(sim):
    c = sim["combo"]
    assert c["mid"]["combo"] == 3 and c["mid"]["best"] == 3 and c["score"] == 60, c
    assert c["gone"]["combo"] == 0 and c["single"] == 0 and c["reset"]["best"] == 0, c


def test_self_tests_and_catalogue(sim):
    assert all(t["ok"] for t in sim["selfTests"]) and all(sim["installed"]), sim["selfTests"]
    assert {a["id"] for a in addons.catalog("dungeon_3d")} == {"floor_modifiers", "combo_counter"}
    med = {a["id"] for a in addons.select("dungeon_3d", "medium", "", template="threejs.third_person_3d.small")}
    assert "combo_counter" in med and "floor_modifiers" not in med
