"""Configuration for the economy simulator."""
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class SimulationConfig:
    """Parameters for the Monte Carlo simulation."""
    num_players: int = 100
    initial_currency_supply: float = 1_000_000.0
    initial_price_index: float = 100.0
    inflation_rate: float = 0.02          # per simulation step
    upgrade_base_cost: float = 100.0
    upgrade_cost_growth: float = 1.1      # multiplier per upgrade level
    currency_creation_rate: float = 0.01  # fraction of supply created per step
    currency_destruction_rate: float = 0.005  # fraction of supply destroyed per step
    simulation_steps: int = 100
    seed: Optional[int] = None

    def __post_init__(self):
        if self.num_players <= 0:
            raise ValueError("num_players must be positive")
        if self.initial_currency_supply <= 0:
            raise ValueError("initial_currency_supply must be positive")
        if self.initial_price_index <= 0:
            raise ValueError("initial_price_index must be positive")
        if self.inflation_rate < 0:
            raise ValueError("inflation_rate cannot be negative")
        if self.upgrade_base_cost <= 0:
            raise ValueError("upgrade_base_cost must be positive")
        if self.upgrade_cost_growth <= 1.0:
            raise ValueError("upgrade_cost_growth must be > 1.0")
        if self.currency_creation_rate < 0:
            raise ValueError("currency_creation_rate cannot be negative")
        if self.currency_destruction_rate < 0:
            raise ValueError("currency_destruction_rate cannot be negative")
        if self.simulation_steps <= 0:
            raise ValueError("simulation_steps must be positive")
        if self.seed is not None and self.seed < 0:
            raise ValueError("seed must be non-negative")