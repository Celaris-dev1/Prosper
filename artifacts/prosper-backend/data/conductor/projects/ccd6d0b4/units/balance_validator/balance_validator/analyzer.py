"""Analysis of combat simulation results.

Detects dominant strategies, TTK outliers, and progression pacing issues.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from .simulator import CombatResult


@dataclass
class BalanceReport:
    """Report of balance analysis."""

    win_rate: float
    avg_ttk: float
    std_ttk: float
    ttk_percentiles: Dict[str, float]
    dominant_strategy_flags: List[str]
    ttk_outlier_flags: List[str]
    progression_flags: List[str]
    raw_results: List[CombatResult] = field(default_factory=list)


class BalanceAnalyzer:
    """Analyzes a list of CombatResult objects for balance issues."""

    def __init__(
        self,
        ttk_lower_bound: float = 2.0,
        ttk_upper_bound: float = 20.0,
        win_rate_lower_bound: float = 0.4,
        win_rate_upper_bound: float = 0.6,
        outlier_percentile: float = 95.0,
    ) -> None:
        self.ttk_lower_bound = ttk_lower_bound
        self.ttk_upper_bound = ttk_upper_bound
        self.win_rate_lower_bound = win_rate_lower_bound
        self.win_rate_upper_bound = win_rate_upper_bound
        self.outlier_percentile = outlier_percentile

    def analyze(self, results: Sequence[CombatResult]) -> BalanceReport:
        """Compute metrics and flag issues."""
        if not results:
            raise ValueError("No results to analyze")

        n = len(results)
        wins = sum(1 for r in results if r.player_won)
        win_rate = wins / n

        ttk_values = [r.time_to_kill for r in results]
        avg_ttk = sum(ttk_values) / n
        variance = sum((t - avg_ttk) ** 2 for t in ttk_values) / n
        std_ttk = variance ** 0.5

        # Percentiles
        sorted_ttk = sorted(ttk_values)
        percentiles = {
            "p10": self._percentile(sorted_ttk, 10),
            "p50": self._percentile(sorted_ttk, 50),
            "p90": self._percentile(sorted_ttk, 90),
            "p95": self._percentile(sorted_ttk, 95),
        }

        dominant_flags = self._detect_dominant_strategies(results)
        ttk_flags = self._detect_ttk_outliers(ttk_values, avg_ttk, std_ttk)
        progression_flags = self._detect_progression_issues(results)

        return BalanceReport(
            win_rate=win_rate,
            avg_ttk=avg_ttk,
            std_ttk=std_ttk,
            ttk_percentiles=percentiles,
            dominant_strategy_flags=dominant_flags,
            ttk_outlier_flags=ttk_flags,
            progression_flags=progression_flags,
            raw_results=list(results),
        )

    @staticmethod
    def _percentile(sorted_values: List[float], percentile: float) -> float:
        """Compute percentile from sorted list."""
        if not sorted_values:
            return 0.0
        k = (len(sorted_values) - 1) * (percentile / 100.0)
        f = int(k)
        c = f + 1
        if c >= len(sorted_values):
            return sorted_values[-1]
        return sorted_values[f] + (k - f) * (sorted_values[c] - sorted_values[f])

    def _detect_dominant_strategies(self, results: Sequence[CombatResult]) -> List[str]:
        """Detect if one side always wins or if damage ratios are extreme."""
        flags = []
        if not results:
            return flags
        win_rate = sum(1 for r in results if r.player_won) / len(results)
        if win_rate > 0.9:
            flags.append("Player strategy is overwhelmingly dominant (win rate > 90%)")
        elif win_rate < 0.1:
            flags.append("Enemy strategy is overwhelmingly dominant (player win rate < 10%)")

        # Check damage efficiency
        avg_damage_dealt = sum(r.damage_dealt for r in results) / len(results)
        avg_damage_taken = sum(r.damage_taken for r in results) / len(results)
        if avg_damage_dealt > 0 and avg_damage_taken > 0:
            ratio = avg_damage_dealt / avg_damage_taken
            if ratio > 3.0:
                flags.append("Player deals >3x damage taken (possible overpowered weapon)")
            elif ratio < 0.33:
                flags.append("Player deals <1/3 damage taken (possible underpowered weapon)")

        return flags

    def _detect_ttk_outliers(
        self, ttk_values: List[float], avg_ttk: float, std_ttk: float
    ) -> List[str]:
        """Flag TTK values outside expected bounds or with high variance."""
        flags = []
        if not ttk_values:
            return flags

        if avg_ttk < self.ttk_lower_bound:
            flags.append(f"Average TTK {avg_ttk:.2f}s is below lower bound {self.ttk_lower_bound}s")
        if avg_ttk > self.ttk_upper_bound:
            flags.append(f"Average TTK {avg_ttk:.2f}s exceeds upper bound {self.ttk_upper_bound}s")

        # Check for extreme outliers (e.g., > 3 std dev)
        if std_ttk > 0:
            for t in ttk_values:
                if abs(t - avg_ttk) > 3 * std_ttk:
                    flags.append(f"TTK outlier detected: {t:.2f}s (avg {avg_ttk:.2f}s, std {std_ttk:.2f}s)")
                    break  # only report first

        # Check percentile spread
        sorted_ttk = sorted(ttk_values)
        p10 = self._percentile(sorted_ttk, 10)
        p90 = self._percentile(sorted_ttk, 90)
        if p90 - p10 > 10.0:
            flags.append(f"TTK spread too wide (p10={p10:.2f}s, p90={p90:.2f}s)")

        return flags

    def _detect_progression_issues(self, results: Sequence[CombatResult]) -> List[str]:
        """Detect if combat is too easy or too hard for progression."""
        flags = []
        if not results:
            return flags

        # If player always wins with high health, maybe too easy
        avg_health_remaining = sum(r.player_health_remaining for r in results) / len(results)
        if avg_health_remaining > 0.8 * results[0].player_health_remaining:  # placeholder
            # Actually we need max health from stats, but we don't have it here.
            # We'll use a heuristic: if player wins and health > 50% of max (assume 100)
            wins_with_high_health = sum(
                1 for r in results if r.player_won and r.player_health_remaining > 50.0
            )
            if wins_with_high_health / len(results) > 0.7:
                flags.append("Player wins too often with >50% health (progression too easy)")

        # If player loses often with low enemy health, maybe too hard
        losses_with_low_enemy_health = sum(
            1 for r in results if not r.player_won and r.enemy_health_remaining < 20.0
        )
        if losses_with_low_enemy_health / len(results) > 0.3:
            flags.append("Player loses often with enemy near death (progression too hard)")

        return flags