"""Analysis of simulation results to detect balance issues."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from statistics import median

from .simulator import Action, SimulationResult


@dataclass
class AnalysisReport:
    """Report of detected balance issues."""

    dominant_strategies: list[str] = field(default_factory=list)
    ttk_outliers: list[float] = field(default_factory=list)
    pacing_issues: list[str] = field(default_factory=list)
    summary: str = ""


class BalanceAnalyzer:
    """Analyzes simulation results for balance problems."""

    def __init__(
        self,
        ttk_outlier_factor: float = 2.0,
        dominance_threshold: float = 0.6,
        pacing_win_rate_drop: float = 0.2,
    ) -> None:
        """Initialize analyzer.

        Args:
            ttk_outlier_factor: TTK values above this factor * median are outliers.
            dominance_threshold: Action used in > this fraction of wins is dominant.
            pacing_win_rate_drop: Win rate drop between consecutive levels that triggers issue.
        """
        self.ttk_outlier_factor = ttk_outlier_factor
        self.dominance_threshold = dominance_threshold
        self.pacing_win_rate_drop = pacing_win_rate_drop

    def analyze(self, result: SimulationResult) -> AnalysisReport:
        """Analyze a simulation result.

        Args:
            result: SimulationResult from CombatSimulator.

        Returns:
            AnalysisReport with detected issues.
        """
        report = AnalysisReport()

        # Dominant strategy detection
        if result.wins > 0:
            action_counts = Counter(result.winning_actions)
            total_wins = result.wins
            for action, count in action_counts.items():
                if count / total_wins > self.dominance_threshold:
                    report.dominant_strategies.append(
                        f"{action.value} used in {count/total_wins:.1%} of wins"
                    )

        # TTK outliers
        if result.ttk_values:
            med = median(result.ttk_values)
            threshold = med * self.ttk_outlier_factor
            report.ttk_outliers = [ttk for ttk in result.ttk_values if ttk > threshold]

        # Pacing issues (simulated by comparing win rates across levels)
        # For this simple version, we check if win rate is too low overall.
        if result.win_rate < 0.5:
            report.pacing_issues.append(
                f"Overall win rate {result.win_rate:.1%} is below 50%"
            )

        # Build summary
        parts = []
        if report.dominant_strategies:
            parts.append("Dominant strategies: " + ", ".join(report.dominant_strategies))
        if report.ttk_outliers:
            parts.append(f"TTK outliers: {len(report.ttk_outliers)} values above threshold")
        if report.pacing_issues:
            parts.append("Pacing issues: " + "; ".join(report.pacing_issues))
        if not parts:
            parts.append("No balance issues detected.")
        report.summary = " ".join(parts)

        return report