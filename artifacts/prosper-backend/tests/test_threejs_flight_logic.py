"""Flight: the autopilot finishes every course, hands-off flight never does, the flight model and terrain behave."""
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
    out = tmp_path_factory.mktemp("fl") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/flight_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_autopilot_finishes_every_course(sim):
    assert len(sim["courses"]) >= 3
    for c in sim["courses"]:
        assert c["clean"]["finished"] and not c["clean"]["crashed"] and c["clean"]["time"] < 120, c
        assert sum(w["finished"] for w in c["wobble"]) >= 2, c


def test_hands_off_never_finishes(sim):
    for c in sim["courses"]:
        assert not c["idle"]["finished"] and c["idle"]["rings"] < c["rings"] // 2, c


def test_rings_clear_the_terrain(sim):
    assert all(c["clear"] >= 14 for c in sim["courses"])


def test_flight_model(sim):
    r = sim["rules"]
    assert r["dive"] and r["climb"] and r["crash"] and r["bankRightTurnsRight"]


def test_flight_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "fly a stunt plane through rings over islands") == "flight_3d"
    assert gf.family_of_3d("", "arcade air race") == "flight_3d"
