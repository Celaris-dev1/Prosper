"""Air hockey: bot-vs-bot matches through puck physics, rails, mallets and goals, plus the individual rules."""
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
    out = tmp_path_factory.mktemp("ah") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/hockey_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_matches_play_to_seven_and_stay_on_the_table(sim):
    ms = sim["matches"]
    assert all(max(m["score"]) == 7 and m["winner"] is not None for m in ms)
    assert all(m["escaped"] == 0 and m["crossed"] == 0 and m["maxSpeed"] <= 11 for m in ms)
    assert all(m["shots"][0] > 20 and m["shots"][1] > 20 for m in ms)


def test_skill_decides_matches(sim):
    lop = [m for m in sim["matches"] if m["a"] != m["b"]]
    assert sum((m["winner"] == 0) == (m["a"] > m["b"]) for m in lop) >= len(lop) - 1


def test_table_rules(sim):
    r = sim["rules"]
    assert r["goal"] == ["1-0", 1] and r["rail"][0] < 0 and r["rail"][1]
    assert r["strike"][0] < -5 and r["halves"] == [True, True]
    assert abs(r["cross"][0] - 0.116) < 0.01 and abs(r["cross"][1] - 0.1) < 0.01 and r["cross"][2] is None
    assert r["match"] == [True, 0, "2-0"] and r["rails"] == 30


def test_airhockey_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a neon air hockey table game") == "airhockey_3d"
