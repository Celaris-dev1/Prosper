"""Data models for the economy simulator."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Dict


@dataclass(frozen=True)
class EconomyConfig:
    """Configuration parameters for the simulation.

    Attributes:
        initial_money: Starting currency for each player.
        income_per_step: Base currency earned per simulation step.
        upgrade_cost_base: Base cost of the first upgrade level.
        upgrade_cost_growth: Multiplicative growth factor for each upgrade level.
        inflation_rate: Annual (per-step) inflation rate as a fraction (0.0 to 1.0).
        max_upgrade_level: Maximum upgrade level a player can reach.
        currency_supply: Total currency in the system (for flow validation).
    """

    initial_money: float = 1000.0
    income_per_step: float = 50.0
    upgrade_cost_base: float = 200.0
    upgrade_cost_growth: float = 1.5
    inflation_rate: float = 0.02
    max_upgrade_level: int = 10
    currency_supply: float = 1_000_000.0

    def __post_init__(self) -> None:
        """Validate configuration values."""
        if self.initial_money < 0:
            raise ValueError("initial_money must be non-negative")
        if self.income_per_step < 0:
            raise ValueError("income_per_step must be non-negative")
        if self.upgrade_cost_base <= 0:
            raise ValueError("upgrade_cost_base must be positive")
        if self.upgrade_cost_growth <= 1.0:
            raise ValueError("upgrade_cost_growth must be > 1.0")
        if not 0.0 <= self.inflation_rate <= 1.0:
            raise ValueError("inflation_rate must be between 0 and 1")
        if self.max_upgrade_level < 1:
            raise ValueError("max_upgrade_level must be at least 1")
        if self.currency_supply <= 0:
            raise ValueError("currency_supply must be positive")


@dataclass
class PlayerState:
    """Mutable state of a single player during simulation."""

    money: float
    upgrade_level: int = 0

    def __init__(self, config: EconomyConfig) -> None:
        self.money = config.initial_money
        self.upgrade_level = 0

    def can_afford(self, cost: float) -> bool:
        return self.money >= cost

    def spend(self, cost: float) -> None:
        if not self.can_afford(cost):
            raise ValueError("Insufficient funds")
        self.money -= cost

    def earn(self, amount: float) -> None:
        self.money += amount


@dataclass
class SimulationResult:
    """Aggregated results from multiple Monte Carlo runs."""

    avg_final_money: float
    std_final_money: float
    inflation_curve: List[float]
    upgrade_affordability: Dict[int, float]  # upgrade level -> fraction of players who could afford it
    currency_flow_stable: bool
    upgrade_pricing_balanced: bool
    inflation_curve_monotonic: bool

    def __post_init__(self) -> None:
        if self.avg_final_money < 0:
            raise ValueError("avg_final_money cannot be negative")
        if self.std_final_money < 0:
            raise ValueError("std_final_money cannot be negative")
        if not self.inflation_curve:
            raise ValueError("inflation_curve cannot be empty")
        if not self.upgrade_affordability:
            raise ValueError("upgrade_affordability cannot be empty")
        if not isinstance(self.currency_flow_stable, bool):
            raise TypeError("currency_flow_stable must be bool")
        if not isinstance(self.upgrade_pricing_balanced, bool):
            raise TypeError("upgrade_pricing_balanced must be bool")
        if not isinstance(self.inflation_curve_monotonic, bool):
            raise TypeError("inflation_curve_monotonic must be bool")