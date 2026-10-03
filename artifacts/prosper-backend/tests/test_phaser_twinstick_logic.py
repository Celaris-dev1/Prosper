"""Twin-stick arena rules: whole runs played headless by a bot that aims, kites and dashes against the real Twinstick module."""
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
    out = tmp_path_factory.mktemp("twinstick") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/twinstick_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=900)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_real_play_wins_on_normal_and_difficulty_orders(sim):
    assert sim["normal"]["winRate"] >= 0.7, sim["normal"]
    assert sim["easy"]["winRate"] >= sim["normal"]["winRate"] > sim["hard"]["winRate"], (sim["easy"], sim["normal"], sim["hard"])


def test_normal_has_tension(sim):
    assert sim["normal"]["avgHpLeft"] < 90, sim["normal"]


def test_standing_still_or_never_dodging_loses(sim):
    for r in sim["idle"]:
        assert r["over"] and not r["won"], r
    assert sim["aimOnly"]["winRate"] == 0, sim["aimOnly"]


def test_dash_moves_fast_gives_invulnerability_and_has_a_cooldown(sim):
    d = sim["dash"]
    assert d["moved"] > 45 and d["inv"] and d["cdBlocked"] and d["ready"], d
    assert sim["dashDodges"]["hp"] == 100


def test_drops_do_what_they_say_and_a_shield_blocks_one_hit(sim):
    dr = sim["drops"]
    assert dr["rapid"]["rapid"] and dr["spread"]["spread"] and dr["shield"]["shield"] and dr["health"]["hp"] == 75
    assert all(v["gone"] for v in dr.values())
    assert sim["shield"] == {"hp": 100, "shield": 0}
    f = sim["fireRate"]
    assert f["rapid"] > f["normal"] * 1.4 and f["spreadBolts"] == 3, f


def test_waves_grow_and_end_with_a_boss(sim):
    s = sim["waves"]["sizes"]
    assert s == sorted(s) and s[-1] > s[0] * 2 and sim["waves"]["boss"]


def test_deterministic_per_seed(sim):
    assert sim["determinism"] == {"same": True, "differs": True}
