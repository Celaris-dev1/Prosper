"""Metrics computation for balance validation."""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from .simulator import BattleResult, Ship, simulate_battle_set


@dataclass
class ShipMatchupResult:
    """Aggregated metrics for a matchup between two ships."""
    ship_a_name: str
    ship_b_name: str
    num_battles: int
    win_rate_a: float  # 0.0 to 1.0
    win_rate_b: float
    draw_rate: float
    avg_ttk_winner: float  # average time to kill for the winning ship
    avg_ttk_loser: float   # average time to kill for the losing ship
    avg_damage_to_winner: float
    avg_damage_to_loser: float


def compute_matchup_metrics(
    ship_a: Ship,
    ship_b: Ship,
    num_battles: int = 1000,
    seed: Optional[int] = None,
) -> ShipMatchupResult:
    """
    Run a battle set and compute aggregate metrics.

    Args:
        ship_a: First ship.
        ship_b: Second ship.
        num_battles: Number of battles.
        seed: Random seed.

    Returns:
        ShipMatchupResult with win rates and TTK statistics.
    """
    results = simulate_battle_set(ship_a, ship_b, num_battles, seed=seed)

    wins_a = 0
    wins_b = 0
    draws = 0
    ttk_winners = []
    ttk_losers = []
    damage_to_winner = []
    damage_to_loser = []

    for r in results:
        if r.winner is None:
            draws += 1
            continue
        if r.winner.name == ship_a.name:
            wins_a += 1
            ttk_winners.append(r.time)
            ttk_losers.append(r.time)  # loser's TTK is same battle time
            damage_to_winner.append(r.damage_dealt_to_winner)
            damage_to_loser.append(r.damage_dealt_to_loser)
        else:
            wins_b += 1
            ttk_winners.append(r.time)
            ttk_losers.append(r.time)
            damage_to_winner.append(r.damage_dealt_to_winner)
            damage_to_loser.append(r.damage_dealt_to_loser)

    total = num_battles
    win_rate_a = wins_a / total
    win_rate_b = wins_b / total
    draw_rate = draws / total

    avg_ttk_winner = statistics.mean(ttk_winners) if ttk_winners else 0.0
    avg_ttk_loser = statistics.mean(ttk_losers) if ttk_losers else 0.0
    avg_damage_to_winner = statistics.mean(damage_to_winner) if damage_to_winner else 0.0
    avg_damage_to_loser = statistics.mean(damage_to_loser) if damage_to_loser else 0.0

    return ShipMatchupResult(
        ship_a_name=ship_a.name,
        ship_b_name=ship_b.name,
        num_battles=num_battles,
        win_rate_a=win_rate_a,
        win_rate_b=win_rate_b,
        draw_rate=draw_rate,
        avg_ttk_winner=avg_ttk_winner,
        avg_ttk_loser=avg_ttk_loser,
        avg_damage_to_winner=avg_damage_to_winner,
        avg_damage_to_loser=avg_damage_to_loser,
    )


def detect_dominant_strategies(
    ships: List[Ship],
    matchup_results: Dict[Tuple[str, str], ShipMatchupResult],
    win_rate_threshold: float = 0.7,
) -> List[str]:
    """
    Detect ships that dominate all others (win rate above threshold).

    Args:
        ships: List of all ships.
        matchup_results: Dict keyed by (ship_a_name, ship_b_name) with metrics.
        win_rate_threshold: Minimum win rate to consider dominant.

    Returns:
        List of ship names that are dominant.
    """
    dominant = []
    for ship in ships:
        all_above = True
        for other in ships:
            if other.name == ship.name:
                continue
            # Find matchup result (order may vary)
            key = (ship.name, other.name)
            if key in matchup_results:
                result = matchup_results[key]
                win_rate = result.win_rate_a
            else:
                key_rev = (other.name, ship.name)
                if key_rev in matchup_results:
                    result = matchup_results[key_rev]
                    win_rate = result.win_rate_b
                else:
                    continue  # no data, skip
            if win_rate < win_rate_threshold:
                all_above = False
                break
        if all_above:
            dominant.append(ship.name)
    return dominant


def detect_ttk_outliers(
    matchup_results: Dict[Tuple[str, str], ShipMatchupResult],
    min_ttk: float = 5.0,
    max_ttk: float = 120.0,
) -> List[Tuple[str, str, float]]:
    """
    Detect matchups with average TTK outside acceptable bounds.

    Args:
        matchup_results: Dict of matchup results.
        min_ttk: Minimum acceptable average TTK (seconds).
        max_ttk: Maximum acceptable average TTK (seconds).

    Returns:
        List of (ship_a, ship_b, avg_ttk) tuples that are outliers.
    """
    outliers = []
    for (a, b), result in matchup_results.items():
        avg_ttk = result.avg_ttk_winner
        if avg_ttk < min_ttk or avg_ttk > max_ttk:
            outliers.append((a, b, avg_ttk))
    return outliers


def check_progression_pacing(
    ships: List[Ship],
    matchup_results: Dict[Tuple[str, str], ShipMatchupResult],
    tier_order: Optional[List[str]] = None,
    expected_win_range: Tuple[float, float] = (0.6, 0.8),
) -> List[str]:
    """
    Check that higher-tier ships beat lower-tier ships within an expected win range.

    Args:
        ships: List of ships.
        matchup_results: Dict of matchup results.
        tier_order: Optional list of ship classes in ascending tier order.
                   If None, uses the order in the ships list.
        expected_win_range: Acceptable win rate range for the higher-tier ship.

    Returns:
        List of warning strings for pacing issues.
    """
    if tier_order is None:
        tier_order = [s.ship_class for s in ships]

    warnings = []
    for i, higher_class in enumerate(tier_order):
        for j, lower_class in enumerate(tier_order):
            if i <= j:
                continue
            # Find ships of these classes
            higher_ships = [s for s in ships if s.ship_class == higher_class]
            lower_ships = [s for s in ships if s.ship_class == lower_class]
            if not higher_ships or not lower_ships:
                continue
            # For each pair, check win rate of higher vs lower
            for hs in higher_ships:
                for ls in lower_ships:
                    key = (hs.name, ls.name)
                    if key in matchup_results:
                        result = matchup_results[key]
                        win_rate = result.win_rate_a
                    else:
                        key_rev = (ls.name, hs.name)
                        if key_rev in matchup_results:
                            result = matchup_results[key_rev]
                            win_rate = result.win_rate_b
                        else:
                            continue
                    if win_rate < expected_win_range[0] or win_rate > expected_win_range[1]:
                        warnings.append(
                            f"Pacing issue: {hs.name} ({higher_class}) vs {ls.name} ({lower_class}) "
                            f"win rate {win_rate:.2f} outside expected {expected_win_range}"
                        )
    return warnings