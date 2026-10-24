"""Fishing: whole days through the angler logic with bots of different skill, plus the bite, spook, snap and slack rules."""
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
    out = tmp_path_factory.mktemp("fs") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/fishing_sim.mjs"), "--bundle", "--format=esm", "--platform=node",
                    f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def avg(days, bot, key):
    xs = [d[key] for d in days if d["bot"] == bot]
    return sum(xs) / len(xs)


def test_days_reward_skill(sim):
    days = sim["days"]
    assert all(d["landed"] >= 5 for d in days), days
    assert avg(days, "pro", "score") > avg(days, "casual", "score") > avg(days, "novice", "score"), days
    assert all(d["snapped"] == 0 and d["lost"] == 0 for d in days if d["bot"] == "pro"), days
    assert sum(d["snapped"] for d in days if d["bot"] == "novice") >= 6, days
    assert sum(d["missed"] for d in days if d["bot"] == "novice") > sum(d["missed"] for d in days if d["bot"] == "pro")
    assert len({s for d in days for s in d["species"]}) >= 6


def test_bite_and_line_rules(sim):
    r = sim["rules"]
    assert r["idle"]["landed"] == 0 and r["idle"]["bites"] == r["idle"]["missed"] > 5
    assert r["spook"] is True
    assert r["recklessSnaps"] >= 8 and r["slackLost"] >= 7


def test_species_follow_distance_and_hour(sim):
    p = sim["rules"]["pick"]
    assert p["near"].get("bluegill", 0) > 1500
    assert p["far"].get("koi", 0) > p["near"].get("koi", 0) and p["far"].get("bluegill", 0) < p["near"]["bluegill"]
    assert p["dusk"].get("catfish", 0) > 300 and "perch" not in p["dusk"]


def test_fishing_brief_routes_to_the_template():
    from conductor import game_families as gf
    assert gf.family_of_3d("", "a relaxing 3d fishing game on a lake") == "fishing_3d"
    assert gf.family_of_3d("", "cast your rod and reel in bass from a dock") == "fishing_3d"
