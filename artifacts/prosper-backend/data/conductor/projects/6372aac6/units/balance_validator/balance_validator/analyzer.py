"""Analysis utilities for Monte Carlo combat simulations.

Provides functions to detect dominant strategies, TTK outliers, and
progression pacing issues.
"""

from __future__ import annotations

import statistics
from collections import Counter
from typing import Iterable, Optional

from .simulator import Ship, Weapon, simulate_combat, CombatResult


def run_monte_carlo(
    ship_a: Ship,
    ship_b: Ship,
    num_simulations: int = 1000,
    seed: Optional[int] = None,
) -> dict:
    """Run multiple combat simulations and aggregate statistics.

    Args:
        ship_a: First ship.
        ship_b: Second ship.
        num_simulations: Number of simulations to run.
        seed: Random seed for reproducibility.

    Returns:
        Dictionary with keys:
            - win_rate_a: fraction of wins for ship_a
            - win_rate_b: fraction of wins for ship_b
            - draw_rate: fraction of draws (timeouts)
            - avg_ttk: average time to kill (only for decisive battles)
            - ttk_std: standard deviation of TTK
            - ttk_percentiles: 10th, 50th, 90th percentiles
            - avg_damage_a: average damage dealt by ship_a
            - avg_damage_b: average damage dealt by ship_b
    """
    if num_simulations <= 0:
        raise ValueError("num_simulations must be positive")

    wins_a = 0
    wins_b = 0
    draws = 0
    ttk_list: list[float] = []
    damage_a_list: list[float] = []
    damage_b_list: list[float] = []

    for i in range(num_simulations):
        # Use a derived seed for each simulation to keep reproducibility.
        sim_seed = seed + i if seed is not None else None
        result = simulate_combat(ship_a, ship_b, seed=sim_seed)
        if result.winner is None:
            draws += 1
        elif result.winner is ship_a:
            wins_a += 1
        else:
            wins_b += 1

        if result.winner is not None:
            ttk_list.append(result.time_to_kill)
        damage_a_list.append(result.damage_dealt_to_winner if result.winner is ship_a else result.damage_dealt_to_loser)
        damage_b_list.append(result.damage_dealt_to_winner if result.winner is ship_b else result.damage_dealt_to_loser)

    total = num_simulations
    stats = {
        "win_rate_a": wins_a / total,
        "win_rate_b": wins_b / total,
        "draw_rate": draws / total,
        "avg_ttk": statistics.mean(ttk_list) if ttk_list else None,
        "ttk_std": statistics.stdev(ttk_list) if len(ttk_list) > 1 else 0.0,
        "ttk_percentiles": {
            "p10": statistics.quantiles(ttk_list, n=10)[0] if ttk_list else None,
            "p50": statistics.median(ttk_list) if ttk_list else None,
            "p90": statistics.quantiles(ttk_list, n=10)[-1] if ttk_list else None,
        },
        "avg_damage_a": statistics.mean(damage_a_list),
        "avg_damage_b": statistics.mean(damage_b_list),
    }
    return stats


def detect_dominant_strategies(
    ship_pool: Iterable[Ship],
    weapon_pool: Iterable[Weapon],
    num_simulations: int = 100,
    seed: Optional[int] = None,
) -> list[dict]:
    """Identify weapon/ship combinations that dominate others.

    For each ship in the pool, we test it against every other ship using a
    default weapon set. Then we also test each weapon against a baseline ship.

    Args:
        ship_pool: Collection of ships to evaluate.
        weapon_pool: Collection of weapons to evaluate.
        num_simulations: Simulations per matchup.
        seed: Random seed.

    Returns:
        List of dictionaries with keys:
            - strategy: description (ship name or weapon name)
            - win_rate: average win rate across all matchups
            - avg_ttk: average TTK when winning
    """
    ships = list(ship_pool)
    weapons = list(weapon_pool)
    if not ships:
        raise ValueError("ship_pool cannot be empty")
    if not weapons:
        raise ValueError("weapon_pool cannot be empty")

    results: list[dict] = []

    # Evaluate ships: each ship vs all others with a standard weapon.
    baseline_weapon = weapons[0]
    for i, ship in enumerate(ships):
        wins = 0
        ttk_sum = 0.0
        matchups = 0
        for j, other in enumerate(ships):
            if i == j:
                continue
            # Give both ships the same baseline weapon for fairness.
            ship_a = Ship(ship.name, ship.hull_points, ship.shield_points, ship.armor_points, [baseline_weapon])
            ship_b = Ship(other.name, other.hull_points, other.shield_points, other.armor_points, [baseline_weapon])
            stats = run_monte_carlo(ship_a, ship_b, num_simulations, seed)
            wins += stats["win_rate_a"] * num_simulations
            if stats["avg_ttk"] is not None:
                ttk_sum += stats["avg_ttk"] * stats["win_rate_a"]
            matchups += 1
        if matchups > 0:
            win_rate = wins / (matchups * num_simulations)
            avg_ttk = ttk_sum / wins if wins > 0 else None
            results.append({
                "strategy": f"Ship: {ship.name}",
                "win_rate": win_rate,
                "avg_ttk": avg_ttk,
            })

    # Evaluate weapons: each weapon on a baseline ship vs another baseline ship.
    baseline_ship = ships[0]
    for weapon in weapons:
        ship_a = Ship(baseline_ship.name, baseline_ship.hull_points, baseline_ship.shield_points, baseline_ship.armor_points, [weapon])
        ship_b = Ship(baseline_ship.name, baseline_ship.hull_points, baseline_ship.shield_points, baseline_ship.armor_points, [weapon])
        stats = run_monte_carlo(ship_a, ship_b, num_simulations, seed)
        # Since both ships are identical, win rate should be ~0.5, but we care about TTK.
        results.append({
            "strategy": f"Weapon: {weapon.name}",
            "win_rate": stats["win_rate_a"],
            "avg_ttk": stats["avg_ttk"],
        })

    # Sort by win rate descending.
    results.sort(key=lambda x: x["win_rate"], reverse=True)
    return results


def detect_ttk_outliers(
    results: Iterable[CombatResult],
    threshold: float = 2.0,
) -> list[CombatResult]:
    """Find combat results with unusually high or low TTK.

    Uses the interquartile range (IQR) method. A result is an outlier if its
    TTK is below Q1 - threshold*IQR or above Q3 + threshold*IQR.

    Args:
        results: Iterable of CombatResult objects.
        threshold: Multiplier for IQR (default 2.0).

    Returns:
        List of outlier CombatResult objects.
    """
    ttk_values = [r.time_to_kill for r in results if r.winner is not None]
    if len(ttk_values) < 4:
        return []

    q1, q3 = statistics.quantiles(ttk_values, n=4)[0], statistics.quantiles(ttk_values, n=4)[2]
    iqr = q3 - q1
    lower = q1 - threshold * iqr
    upper = q3 + threshold * iqr

    outliers = []
    for r in results:
        if r.winner is not None and (r.time_to_kill < lower or r.time_to_kill > upper):
            outliers.append(r)
    return outliers


def analyze_progression_pacing(
    ship_tiers: Iterable[Ship],
    num_simulations: int = 100,
    seed: Optional[int] = None,
) -> dict:
    """Analyze progression pacing by comparing consecutive ship tiers.

    For each adjacent pair of ships in the tier list, we compute the win rate
    of the higher tier against the lower tier. A healthy progression should
    show a clear advantage for higher tiers without being overwhelming.

    Args:
        ship_tiers: Ordered list of ships from lowest to highest tier.
        num_simulations: Simulations per matchup.
        seed: Random seed.

    Returns:
        Dictionary with:
            - tier_matchups: list of dicts with tier names, win_rate, avg_ttk
            - pacing_issues: list of strings describing potential problems
    """
    tiers = list(ship_tiers)
    if len(tiers) < 2:
        raise ValueError("At least two ship tiers are required")

    matchups = []
    issues = []

    for i in range(len(tiers) - 1):
        lower = tiers[i]
        higher = tiers[i + 1]
        stats = run_monte_carlo(higher, lower, num_simulations, seed)
        win_rate = stats["win_rate_a"]  # higher tier is ship_a
        avg_ttk = stats["avg_ttk"]
        matchups.append({
            "lower_tier": lower.name,
            "higher_tier": higher.name,
            "win_rate_higher": win_rate,
            "avg_ttk": avg_ttk,
        })

        # Heuristic: if win rate is below 0.6, higher tier is too weak.
        if win_rate < 0.6:
            issues.append(
                f"Tier '{higher.name}' does not clearly beat '{lower.name}' "
                f"(win rate {win_rate:.2f}). Consider buffing higher tier."
            )
        # If win rate is above 0.95, higher tier is too strong.
        elif win_rate > 0.95:
            issues.append(
                f"Tier '{higher.name}' overwhelmingly beats '{lower.name}' "
                f"(win rate {win_rate:.2f}). Consider nerfing higher tier."
            )

    return {
        "tier_matchups": matchups,
        "pacing_issues": issues,
    }