"""Analysis functions for balance validation."""

from __future__ import annotations

from typing import Dict, List, Tuple

from .simulator import Ship, MonteCarloSimulator


def detect_dominant_strategies(
    ships: List[Ship],
    simulator: MonteCarloSimulator,
    iterations: int = 500,
    threshold: float = 0.65,
) -> List[Dict[str, object]]:
    """
    Detect ship classes that win more than `threshold` against all other classes.
    Returns list of dominant ship entries.
    """
    results = []
    for ship_a in ships:
        win_rates = []
        for ship_b in ships:
            if ship_a is ship_b:
                continue
            stats = simulator.run_battle(ship_a, ship_b, iterations)
            win_rates.append(stats["win_rate_a"])
        avg_win_rate = sum(win_rates) / len(win_rates) if win_rates else 0.0
        if avg_win_rate > threshold:
            results.append({
                "ship": ship_a.name,
                "class": ship_a.ship_class.value,
                "avg_win_rate": avg_win_rate,
                "win_rates": win_rates,
            })
    return results


def detect_ttk_outliers(
    ships: List[Ship],
    simulator: MonteCarloSimulator,
    iterations: int = 500,
    z_score_threshold: float = 2.0,
) -> List[Dict[str, object]]:
    """
    Find ships with unusually low or high average TTK against all others.
    Uses z-score relative to all matchups.
    """
    ttk_matrix = []
    for ship_a in ships:
        row = []
        for ship_b in ships:
            if ship_a is ship_b:
                row.append(None)
            else:
                stats = simulator.run_battle(ship_a, ship_b, iterations)
                row.append(stats["avg_ttk"])
        ttk_matrix.append(row)

    # Flatten non-None values
    all_ttks = [ttk for row in ttk_matrix for ttk in row if ttk is not None]
    mean_ttk = sum(all_ttks) / len(all_ttks)
    variance = sum((x - mean_ttk) ** 2 for x in all_ttks) / len(all_ttks)
    stddev = variance ** 0.5

    outliers = []
    for i, ship_a in enumerate(ships):
        for j, ship_b in enumerate(ships):
            if i == j:
                continue
            ttk = ttk_matrix[i][j]
            z = (ttk - mean_ttk) / stddev if stddev > 0 else 0.0
            if abs(z) > z_score_threshold:
                outliers.append({
                    "attacker": ship_a.name,
                    "defender": ship_b.name,
                    "ttk": ttk,
                    "z_score": z,
                    "direction": "fast" if z < 0 else "slow",
                })
    return outliers


def detect_progression_pacing_issues(
    ships: List[Ship],
    simulator: MonteCarloSimulator,
    iterations: int = 500,
    tier_win_threshold: float = 0.7,
) -> List[Dict[str, object]]:
    """
    Check if higher-tier ships are too dominant over lower-tier ships.
    Returns list of problematic tier matchups.
    """
    issues = []
    tiers = sorted(set(ship.tier for ship in ships))
    for tier_low in tiers:
        for tier_high in tiers:
            if tier_high <= tier_low:
                continue
            low_ships = [s for s in ships if s.tier == tier_low]
            high_ships = [s for s in ships if s.tier == tier_high]
            if not low_ships or not high_ships:
                continue
            # Average win rate of high tier vs low tier
            win_rates = []
            for high in high_ships:
                for low in low_ships:
                    stats = simulator.run_battle(high, low, iterations)
                    win_rates.append(stats["win_rate_a"])
            avg_win = sum(win_rates) / len(win_rates) if win_rates else 0.0
            if avg_win > tier_win_threshold:
                issues.append({
                    "lower_tier": tier_low,
                    "higher_tier": tier_high,
                    "avg_win_rate_high": avg_win,
                    "sample_size": len(win_rates),
                })
    return issues