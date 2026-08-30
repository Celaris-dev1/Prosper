"""Monte Carlo economy simulation engine."""

from __future__ import annotations

import math
import random
from typing import List, Dict

from .models import EconomyConfig, PlayerState, SimulationResult


class EconomySimulator:
    """Runs Monte Carlo simulations of the Celaris economy."""

    def __init__(self, config: EconomyConfig, seed: int | None = None) -> None:
        self.config = config
        self._rng = random.Random(seed)

    def _upgrade_cost(self, level: int) -> float:
        """Compute the cost to upgrade from `level` to `level+1`."""
        return self.config.upgrade_cost_base * (self.config.upgrade_cost_growth ** level)

    def _simulate_single_run(self, steps: int) -> PlayerState:
        """Simulate one player's progression over `steps` steps."""
        player = PlayerState(self.config)
        for _ in range(steps):
            # Earn income (adjusted for inflation)
            income = self.config.income_per_step * (1 + self.config.inflation_rate) ** steps
            player.earn(income)

            # Attempt to upgrade if affordable and not maxed
            if player.upgrade_level < self.config.max_upgrade_level:
                cost = self._upgrade_cost(player.upgrade_level)
                if player.can_afford(cost):
                    player.spend(cost)
                    player.upgrade_level += 1

        return player

    def _compute_inflation_curve(self, steps: int) -> List[float]:
        """Generate the inflation curve over the simulation horizon."""
        curve = []
        for t in range(steps + 1):
            curve.append((1 + self.config.inflation_rate) ** t)
        return curve

    def _compute_upgrade_affordability(self, runs: List[PlayerState]) -> Dict[int, float]:
        """For each upgrade level, compute the fraction of players who reached it."""
        max_level = self.config.max_upgrade_level
        counts = [0] * (max_level + 1)
        for player in runs:
            counts[player.upgrade_level] += 1
        total = len(runs)
        return {level: count / total for level, count in enumerate(counts)}

    def run(self, num_runs: int = 1000, steps: int = 100) -> SimulationResult:
        """Run the Monte Carlo simulation and return aggregated results."""
        if num_runs <= 0:
            raise ValueError("num_runs must be positive")
        if steps <= 0:
            raise ValueError("steps must be positive")

        final_moneys: List[float] = []
        players: List[PlayerState] = []
        for _ in range(num_runs):
            player = self._simulate_single_run(steps)
            players.append(player)
            final_moneys.append(player.money)

        avg_money = sum(final_moneys) / num_runs
        variance = sum((m - avg_money) ** 2 for m in final_moneys) / num_runs
        std_money = math.sqrt(variance)

        inflation_curve = self._compute_inflation_curve(steps)
        upgrade_affordability = self._compute_upgrade_affordability(players)

        # Validation checks
        currency_flow_stable = self._check_currency_flow(avg_money, steps)
        upgrade_pricing_balanced = self._check_upgrade_pricing(upgrade_affordability)
        inflation_curve_monotonic = all(
            inflation_curve[i] <= inflation_curve[i + 1]
            for i in range(len(inflation_curve) - 1)
        )

        return SimulationResult(
            avg_final_money=avg_money,
            std_final_money=std_money,
            inflation_curve=inflation_curve,
            upgrade_affordability=upgrade_affordability,
            currency_flow_stable=currency_flow_stable,
            upgrade_pricing_balanced=upgrade_pricing_balanced,
            inflation_curve_monotonic=inflation_curve_monotonic,
        )

    def _check_currency_flow(self, avg_final_money: float, steps: int) -> bool:
        """Check that the average money does not grow unboundedly relative to supply."""
        # Heuristic: average money should not exceed 10% of total currency supply
        return avg_final_money <= 0.1 * self.config.currency_supply

    def _check_upgrade_pricing(self, affordability: Dict[int, float]) -> bool:
        """Check that upgrade costs are not too steep (most players reach mid-level)."""
        # Heuristic: at least 50% of players should reach level 3 or higher
        mid_level = min(3, self.config.max_upgrade_level)
        fraction_reached_mid = sum(
            frac for level, frac in affordability.items() if level >= mid_level
        )
        return fraction_reached_mid >= 0.5


def run_validation(config: EconomyConfig, num_runs: int = 1000, steps: int = 100) -> SimulationResult:
    """Convenience wrapper to run a full validation with default parameters."""
    simulator = EconomySimulator(config)
    return simulator.run(num_runs, steps)