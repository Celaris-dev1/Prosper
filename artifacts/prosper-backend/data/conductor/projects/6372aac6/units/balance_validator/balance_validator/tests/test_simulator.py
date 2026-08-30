"""Tests for the balance validator simulator and analyzer."""

import pytest

from balance_validator.simulator import (
    DamageType,
    DefenseType,
    Weapon,
    Ship,
    simulate_combat,
    default_ship,
    default_weapon,
)
from balance_validator.analyzer import (
    run_monte_carlo,
    detect_dominant_strategies,
    detect_ttk_outliers,
    analyze_progression_pacing,
)


def test_damage_multipliers():
    """Verify damage multipliers are applied correctly."""
    # Kinetic vs shield: 0.7
    ship = Ship("Test", hull_points=100, shield_points=50, armor_points=30, weapons=[default_weapon()])
    weapon = default_weapon(damage_type=DamageType.KINETIC, base_damage=10)
    # Manually apply damage
    from balance_validator.simulator import _apply_damage
    dealt = _apply_damage(ship, 10, DamageType.KINETIC)
    assert dealt == pytest.approx(7.0)
    assert ship.shield_points == pytest.approx(43.0)


def test_simulate_combat_deterministic():
    """Same seed should produce same result."""
    ship_a = default_ship("A", hull_points=100, shield_points=50, armor_points=30)
    ship_b = default_ship("B", hull_points=100, shield_points=50, armor_points=30)
    result1 = simulate_combat(ship_a, ship_b, seed=42)
    result2 = simulate_combat(ship_a, ship_b, seed=42)
    assert result1.time_to_kill == result2.time_to_kill
    assert result1.winner is result2.winner


def test_simulate_combat_winner():
    """A ship with much higher damage should win."""
    strong_weapon = default_weapon(base_damage=50, fire_rate=5.0)
    weak_weapon = default_weapon(base_damage=1, fire_rate=0.1)
    strong = Ship("Strong", hull_points=100, shield_points=50, armor_points=30, weapons=[strong_weapon])
    weak = Ship("Weak", hull_points=100, shield_points=50, armor_points=30, weapons=[weak_weapon])
    result = simulate_combat(strong, weak, max_time=60, seed=1)
    assert result.winner is strong
    assert result.time_to_kill < 60


def test_simulate_combat_timeout():
    """Two ships with no weapons should timeout."""
    ship_a = Ship("A", hull_points=100, shield_points=50, armor_points=30, weapons=[])
    ship_b = Ship("B", hull_points=100, shield_points=50, armor_points=30, weapons=[])
    with pytest.raises(ValueError):
        simulate_combat(ship_a, ship_b, max_time=10)


def test_run_monte_carlo_stats():
    """Monte Carlo should produce reasonable win rates."""
    ship_a = default_ship("A", hull_points=100, shield_points=50, armor_points=30)
    ship_b = default_ship("B", hull_points=100, shield_points=50, armor_points=30)
    stats = run_monte_carlo(ship_a, ship_b, num_simulations=100, seed=123)
    assert stats["win_rate_a"] == pytest.approx(0.5, abs=0.1)
    assert stats["win_rate_b"] == pytest.approx(0.5, abs=0.1)
    assert stats["draw_rate"] == 0.0
    assert stats["avg_ttk"] is not None


def test_detect_dominant_strategies():
    """Dominant strategy detection should return sorted results."""
    ship1 = default_ship("Ship1", hull_points=100, shield_points=50, armor_points=30)
    ship2 = default_ship("Ship2", hull_points=200, shield_points=100, armor_points=60)
    weapon1 = default_weapon("W1", base_damage=10)
    weapon2 = default_weapon("W2", base_damage=20)
    results = detect_dominant_strategies([ship1, ship2], [weapon1, weapon2], num_simulations=20, seed=7)
    assert len(results) == 4
    # Ship2 should have higher win rate than Ship1
    ship1_result = next(r for r in results if r["strategy"] == "Ship: Ship1")
    ship2_result = next(r for r in results if r["strategy"] == "Ship: Ship2")
    assert ship2_result["win_rate"] > ship1_result["win_rate"]


def test_detect_ttk_outliers():
    """Outlier detection should flag extreme TTKs."""
    results = []
    for i in range(10):
        ship_a = default_ship("A", hull_points=100, shield_points=50, armor_points=30)
        ship_b = default_ship("B", hull_points=100, shield_points=50, armor_points=30)
        # Force a very fast kill for one simulation
        if i == 5:
            ship_a.weapons[0].base_damage = 1000
        result = simulate_combat(ship_a, ship_b, seed=i)
        results.append(result)
    outliers = detect_ttk_outliers(results, threshold=2.0)
    assert len(outliers) == 1
    assert outliers[0].time_to_kill < 1.0


def test_analyze_progression_pacing():
    """Progression pacing should flag too-strong or too-weak tiers."""
    tier1 = default_ship("Tier1", hull_points=100, shield_points=50, armor_points=30)
    tier2 = default_ship("Tier2", hull_points=150, shield_points=75, armor_points=45)
    tier3 = default_ship("Tier3", hull_points=200, shield_points=100, armor_points=60)
    report = analyze_progression_pacing([tier1, tier2, tier3], num_simulations=50, seed=99)
    assert len(report["tier_matchups"]) == 2
    # Tier2 should beat Tier1 with moderate win rate
    assert report["tier_matchups"][0]["win_rate_higher"] > 0.5
    # No pacing issues expected for balanced ships
    assert report["pacing_issues"] == []