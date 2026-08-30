"""Unit tests for the economy simulator."""
import unittest
from economy_simulator import (
    SimulationConfig,
    EconomyState,
    run_simulation,
    validate_config,
)

class TestConfigValidation(unittest.TestCase):
    def test_valid_config(self):
        config = SimulationConfig()
        validate_config(config)  # should not raise

    def test_invalid_num_players(self):
        with self.assertRaises(ValueError):
            SimulationConfig(num_players=0)

    def test_invalid_inflation_rate(self):
        with self.assertRaises(ValueError):
            SimulationConfig(inflation_rate=-0.1)

    def test_invalid_upgrade_growth(self):
        with self.assertRaises(ValueError):
            SimulationConfig(upgrade_cost_growth=1.0)

    def test_invalid_seed(self):
        with self.assertRaises(ValueError):
            SimulationConfig(seed=-1)

class TestEconomyState(unittest.TestCase):
    def test_negative_currency(self):
        with self.assertRaises(ValueError):
            EconomyState(currency_supply=-1, price_index=100, upgrade_cost_multiplier=1.0)

    def test_negative_player_wealth(self):
        with self.assertRaises(ValueError):
            EconomyState(
                currency_supply=100,
                price_index=100,
                upgrade_cost_multiplier=1.0,
                player_wealth={"p1": -5},
            )

class TestSimulation(unittest.TestCase):
    def test_deterministic_with_seed(self):
        config1 = SimulationConfig(seed=42)
        config2 = SimulationConfig(seed=42)
        result1 = run_simulation(config1)
        result2 = run_simulation(config2)
        self.assertEqual(result1.final_currency_supply, result2.final_currency_supply)
        self.assertEqual(result1.final_price_index, result2.final_price_index)
        self.assertEqual(result1.upgrade_cost_curve, result2.upgrade_cost_curve)
        self.assertEqual(result1.inflation_curve, result2.inflation_curve)

    def test_currency_supply_non_negative(self):
        config = SimulationConfig(seed=1)
        result = run_simulation(config)
        self.assertGreaterEqual(result.final_currency_supply, 0)

    def test_price_index_increases_with_inflation(self):
        config = SimulationConfig(inflation_rate=0.05, simulation_steps=10, seed=7)
        result = run_simulation(config)
        self.assertGreater(result.final_price_index, config.initial_price_index)

    def test_upgrade_cost_curve_grows(self):
        config = SimulationConfig(simulation_steps=20, seed=3)
        result = run_simulation(config)
        self.assertGreater(result.upgrade_cost_curve[-1], result.upgrade_cost_curve[0])

    def test_currency_flow_balance(self):
        config = SimulationConfig(simulation_steps=5, seed=11)
        result = run_simulation(config)
        # Balance should be positive if creation > destruction + sinks
        # We just check it's a finite number.
        self.assertIsInstance(result.currency_flow_balance, float)

    def test_simulation_steps_count(self):
        config = SimulationConfig(simulation_steps=15, seed=2)
        result = run_simulation(config)
        self.assertEqual(len(result.upgrade_cost_curve), 15)
        self.assertEqual(len(result.inflation_curve), 15)

if __name__ == "__main__":
    unittest.main()