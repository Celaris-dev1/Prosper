"""Unit tests for the economy simulator."""

import pytest

from economy_simulator.models import EconomyConfig, PlayerState, SimulationResult
from economy_simulator.simulator import EconomySimulator, run_validation


def test_config_validation():
    with pytest.raises(ValueError):
        EconomyConfig(initial_money=-1)
    with pytest.raises(ValueError):
        EconomyConfig(upgrade_cost_growth=1.0)
    with pytest.raises(ValueError):
        EconomyConfig(inflation_rate=1.5)


def test_player_state():
    config = EconomyConfig()
    player = PlayerState(config)
    assert player.money == config.initial_money
    assert player.upgrade_level == 0
    player.earn(100)
    assert player.money == config.initial_money + 100
    player.spend(50)
    assert player.money == config.initial_money + 50
    with pytest.raises(ValueError):
        player.spend(10000)


def test_simulation_run():
    config = EconomyConfig()
    sim = EconomySimulator(config, seed=42)
    result = sim.run(num_runs=10, steps=20)
    assert isinstance(result, SimulationResult)
    assert result.avg_final_money >= 0
    assert result.std_final_money >= 0
    assert len(result.inflation_curve) == 21
    assert result.inflation_curve[0] == 1.0
    assert result.inflation_curve[-1] > 1.0
    assert result.inflation_curve_monotonic is True
    assert set(result.upgrade_affordability.keys()) == set(range(config.max_upgrade_level + 1))


def test_currency_flow_stability():
    config = EconomyConfig(currency_supply=1000, initial_money=100, income_per_step=10)
    sim = EconomySimulator(config, seed=1)
    result = sim.run(num_runs=5, steps=10)
    # With low supply, average money should exceed threshold -> unstable
    assert result.currency_flow_stable is False


def test_upgrade_pricing_balanced():
    config = EconomyConfig(upgrade_cost_base=10, upgrade_cost_growth=1.1, income_per_step=100)
    sim = EconomySimulator(config, seed=2)
    result = sim.run(num_runs=20, steps=50)
    assert result.upgrade_pricing_balanced is True


def test_run_validation():
    config = EconomyConfig()
    result = run_validation(config, num_runs=5, steps=10)
    assert isinstance(result, SimulationResult)