"""Starlane (space trader) economy: whole careers played headless by a trading bot against the real Market module."""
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
    out = tmp_path_factory.mktemp("trader") / "sim.mjs"
    subprocess.run(["npx", "--yes", "esbuild@0.24.0", str(ROOT / "tests/js/trader_sim.mjs"), "--bundle", "--format=esm", "--platform=node", f"--outfile={out}", "--log-level=error"], check=True, cwd=ROOT)
    r = subprocess.run(["node", str(out)], capture_output=True, text=True, timeout=600)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout.strip().splitlines()[-1])


def test_good_trading_wins_in_a_sensible_time_and_difficulty_orders(sim):
    assert sim["good"]["winRate"] == 1 and 6 <= sim["good"]["avgMinutes"] <= 14, sim["good"]
    assert sim["easy"]["winRate"] == 1 and sim["easy"]["avgMinutes"] < sim["good"]["avgMinutes"], sim["easy"]
    assert sim["hard"]["winRate"] < sim["good"]["winRate"], sim["hard"]


def test_doing_nothing_or_trading_at_random_does_not_win(sim):
    assert sim["idle"] == {"credits": 500, "won": False}
    assert sim["random"]["winRate"] == 0, sim["random"]


def test_prices_stay_sane_and_every_station_buys_for_less_than_it_sells(sim):
    assert 0.3 <= sim["bounds"]["lo"] and sim["bounds"]["hi"] <= 3 and sim["bounds"]["spreadOk"], sim["bounds"]
    assert sim["production"] == {"cheap": True, "dear": True}, "goods a station makes must be cheap there and goods it wants dear"


def test_trades_move_prices_against_the_player_then_prices_recover(sim):
    i = sim["impact"]
    assert i["p1"] > i["p0"], "buying 40 units must raise the price"
    assert i["p2"] < i["p0"], "selling them back must push the buy price below where it started"
    assert i["loop"] and i["cost"] / i["bought"] > i["p0"], "buying and selling at one station must lose money, and a big order costs more than n times the first price"
    assert abs(i["p3"] - i["p0"]) <= 0.2 * i["p0"] + 2, "the market recovers after a few minutes"


def test_the_hold_credits_and_services_obey_the_rules(sim):
    c = sim["capacity"]
    assert c["bought"] == 20 and c["used"] == 20 and c["brokeBought"] == 1 and c["brokeLeft"], c      # capped by the hold, and by money
    assert c["sold"] == 5 and c["empty"] == 0, c                                                        # cannot sell more than held; an empty good leaves the hold
    s = sim["services"]
    assert s["refuelled"] == 33 and s["creditsAfterFuel"] == 1 and s["repaired"] == 30 and s["hullFull"], s
    assert s["up"] == [True, True, False] and s["cap"] == 40, s                                         # two cargo upgrades at most


def test_flying_costs_fuel_and_boost_costs_three_times_as_much(sim):
    f = sim["fuel"]
    assert 15 < f["cross"] < 40 and abs(f["boost"] / f["cross"] - 3) < 1e-9, f


def test_deterministic_per_seed(sim):
    assert sim["determinism"] == {"same": True, "differs": True}
