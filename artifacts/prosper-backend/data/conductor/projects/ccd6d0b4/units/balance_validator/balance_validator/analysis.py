"""
Analysis and validation of simulation results.

Computes win rates, TTK percentiles, and flags potential balance issues
such as dominant strategies, TTK outliers, and pacing problems.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from typing import Optional

from .simulator import SimulationConfig, SimulationResult, simulate_combat


@dataclass
class BalanceReport:
    """Report containing balance analysis results."""

    win_rate: float
    avg_player_ttk: Optional[float]
    avg_enemy_ttk: Optional[float]
    ttk_percentiles: dict[str, float] = field(default_factory=dict)
    flags: list[str] = field(default_factory=list)

    def add_flag(self, message: str) -> None:
        self.flags.append(message)


def _percentile(data: list[float], percentile: float) -> float:
    """Compute a percentile from a list of numbers."""
    if not data:
        return 0.0
    sorted_data = sorted(data)
    k = (len(sorted_data) - 1) * (percentile / 100.0)
    f = int(k)
    c = f + 1
    if c >= len(sorted_data):
        return sorted_data[-1]
    return sorted_data[f] + (k - f) * (sorted_data[c] - sorted_data[f])


def analyze_simulation(result: SimulationResult) -> BalanceReport:
    """
    Analyze a simulation result and produce a BalanceReport.

    Flags are added for:
    - Dominant strategy (win rate > 0.7 or < 0.3)
    - TTK outliers (average TTK < 1s or > 30s)
    - Pacing issues (high timeout rate > 10%)
    """
    report = BalanceReport(
        win_rate=result.player_win_rate,
        avg_player_ttk=statistics.mean(result.player_ttk) if result.player_ttk else None,
        avg_enemy_ttk=statistics.mean(result.enemy_ttk) if result.enemy_ttk else None,
    )

    # TTK percentiles (combined for both sides)
    all_ttk = result.player_ttk + result.enemy_ttk
    if all_ttk:
        report.ttk_percentiles = {
            "p10": _percentile(all_ttk, 10),
            "p50": _percentile(all_ttk, 50),
            "p90": _percentile(all_ttk, 90),
        }

    # Dominance detection
    if result.player_win_rate > 0.7:
        report.add_flag(f"Player dominant: win rate {result.player_win_rate:.2f} > 0.7")
    elif result.player_win_rate < 0.3:
        report.add_flag(f"Enemy dominant: win rate {result.player_win_rate:.2f} < 0.3")

    # TTK outliers
    if report.avg_player_ttk is not None and report.avg_player_ttk < 1.0:
        report.add_flag(f"Player TTK too short: {report.avg_player_ttk:.2f}s < 1s")
    if report.avg_player_ttk is not None and report.avg_player_ttk > 30.0:
        report.add_flag(f"Player TTK too long: {report.avg_player_ttk:.2f}s > 30s")
    if report.avg_enemy_ttk is not None and report.avg_enemy_ttk < 1.0:
        report.add_flag(f"Enemy TTK too short: {report.avg_enemy_ttk:.2f}s < 1s")
    if report.avg_enemy_ttk is not None and report.avg_enemy_ttk > 30.0:
        report.add_flag(f"Enemy TTK too long: {report.avg_enemy_ttk:.2f}s > 30s")

    # Pacing: timeout rate
    timeout_rate = result.timeouts / result.total_encounters if result.total_encounters else 0.0
    if timeout_rate > 0.1:
        report.add_flag(f"High timeout rate: {timeout_rate:.2f} > 0.1")

    return report


def validate_balance(config: SimulationConfig) -> BalanceReport:
    """
    Run simulation and analysis, returning a BalanceReport.

    This is the main entry point for the service.
    """
    result = simulate_combat(config)
    return analyze_simulation(result)