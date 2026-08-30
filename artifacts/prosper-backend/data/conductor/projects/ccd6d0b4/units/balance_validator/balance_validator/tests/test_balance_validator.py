"""
Tests for the balance validator service.
"""

import unittest

from balance_validator import (
    CombatantStats,
    SimulationConfig,
    simulate_combat,
    analyze_simulation,
    validate_balance,
)


class TestSimulation(unittest.TestCase):
    def test_deterministic_with_seed(self):
        """Same seed should produce identical results."""
        stats = CombatantStats(health=100, damage=10, fire_rate=1.0, accuracy=0.8)
        config1 = SimulationConfig(stats, stats, num_simulations=100, random_seed=42)
        config2 = SimulationConfig(stats, stats, num_simulations=100, random_seed=42)
        result1 = simulate_combat(config1)
        result2 = simulate_combat(config2)
        self.assertEqual(result1.player_wins, result2.player_wins)
        self.assertEqual(result1.enemy_wins, result2.enemy_wins)
        self.assertEqual(result1.player_ttk, result2.player_ttk)
        self.assertEqual(result1.enemy_ttk, result2.enemy_ttk)

    def test_identical_stats_yield_roughly_half_wins(self):
        """With identical stats, win rate should be near 0.5."""
        stats = CombatantStats(health=100, damage=10, fire_rate=1.0, accuracy=0.8)
        config = SimulationConfig(stats, stats, num_simulations=1000, random_seed=1)
        result = simulate_combat(config)
        self.assertGreater(result.player_win_rate, 0.4)
        self.assertLess(result.player_win_rate, 0.6)

    def test_stronger_player_wins_most(self):
        """A player with much higher damage should win most encounters."""
        player = CombatantStats(health=100, damage=50, fire_rate=1.0, accuracy=1.0)
        enemy = CombatantStats(health=100, damage=5, fire_rate=1.0, accuracy=1.0)
        config = SimulationConfig(player, enemy, num_simulations=100, random_seed=2)
        result = simulate_combat(config)
        self.assertGreater(result.player_win_rate, 0.9)

    def test_timeout_occurs_when_damage_zero(self):
        """If both have zero damage, all encounters should timeout."""
        player = CombatantStats(health=100, damage=0, fire_rate=1.0, accuracy=1.0)
        enemy = CombatantStats(health=100, damage=0, fire_rate=1.0, accuracy=1.0)
        config = SimulationConfig(player, enemy, num_simulations=10, random_seed=3)
        result = simulate_combat(config)
        self.assertEqual(result.timeouts, 10)


class TestAnalysis(unittest.TestCase):
    def test_dominant_flag(self):
        """Win rate > 0.7 should produce a dominance flag."""
        player = CombatantStats(health=100, damage=50, fire_rate=1.0, accuracy=1.0)
        enemy = CombatantStats(health=100, damage=5, fire_rate=1.0, accuracy=1.0)
        config = SimulationConfig(player, enemy, num_simulations=100, random_seed=4)
        report = validate_balance(config)
        self.assertTrue(any("dominant" in flag.lower() for flag in report.flags))

    def test_ttk_outlier_flag(self):
        """Very short TTK should produce a flag."""
        player = CombatantStats(health=10, damage=100, fire_rate=10.0, accuracy=1.0)
        enemy = CombatantStats(health=10, damage=100, fire_rate=10.0, accuracy=1.0)
        config = SimulationConfig(player, enemy, num_simulations=100, random_seed=5)
        report = validate_balance(config)
        self.assertTrue(any("ttk too short" in flag.lower() for flag in report.flags))

    def test_no_flags_for_balanced(self):
        """Balanced stats should produce no flags."""
        stats = CombatantStats(health=100, damage=10, fire_rate=1.0, accuracy=0.8)
        config = SimulationConfig(stats, stats, num_simulations=1000, random_seed=6)
        report = validate_balance(config)
        self.assertEqual(report.flags, [])


class TestInputValidation(unittest.TestCase):
    def test_invalid_health(self):
        with self.assertRaises(ValueError):
            CombatantStats(health=0, damage=10, fire_rate=1.0, accuracy=0.8)

    def test_invalid_accuracy(self):
        with self.assertRaises(ValueError):
            CombatantStats(health=100, damage=10, fire_rate=1.0, accuracy=1.5)

    def test_invalid_num_simulations(self):
        stats = CombatantStats(health=100, damage=10, fire_rate=1.0, accuracy=0.8)
        with self.assertRaises(ValueError):
            SimulationConfig(stats, stats, num_simulations=0)


if __name__ == "__main__":
    unittest.main()