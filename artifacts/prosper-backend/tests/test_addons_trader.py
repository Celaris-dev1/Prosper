"""Space-trader add-ons (market events, bounty hunter) against a fake trader glue that uses the real Market."""
import json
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
    out = tmp_path_factory.mktemp("trader_addons") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/trader_addons_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_an_event_moves_the_real_price_is_announced_and_then_restores_it(sim):
    e = sim["events"]
    assert e["announced"] and e["moved"] and e["restored"] and e["backToNormalToast"] and e["fired"] >= 2, e


def test_events_wait_while_not_playing_and_a_new_game_clears_the_shock(sim):
    assert sim["pausedNoEvents"] == 0
    assert sim["restart"] == {"hadEvent": True, "shocksCleared": True, "fired": 0}, sim["restart"]


def test_the_scheduler_is_steady_and_never_repeats_an_event(sim):
    s = sim["scheduler"]
    assert 8 <= s["n"] <= 25 and s["noRepeat"], s


def test_the_captain_comes_only_in_open_space_is_named_tough_and_counts_when_shot(sim):
    h = sim["hunter"]
    assert h["early"] == 0 and h["spawned"] == 1 and h["hp"] == 14 and h["bounty"] == 400 and h["named"] and "400" in h["toast"], h
    assert h["downed"] == 1 and h["hunting"] is False, h
    assert h["near"] == 0 and h["dockedN"] == 0 and h["afterUndock"] == 1, h


def test_self_tests_and_catalogue(sim):
    assert all(t["ok"] for t in sim["selfTests"]) and all(sim["installed"]), sim["selfTests"]
    assert {a["id"] for a in addons.catalog("space_trader")} == {"market_events", "bounty_hunter"}
    med = {a["id"] for a in addons.select("space_trader", "medium", "", template="threejs.space_trader.small")}
    big = {a["id"] for a in addons.select("space_trader", "large", "", template="threejs.space_trader.small")}
    assert "market_events" in med and "bounty_hunter" not in med and {"market_events", "bounty_hunter"} <= big
