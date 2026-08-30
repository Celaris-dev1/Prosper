"""Data models for the economy simulator."""
from dataclasses import dataclass, field
from typing import List, Dict

@dataclass
class SimulationResult:
    """Result of a Monte Carlo simulation run."""
    final_currency_supply: float
    final_price_index: float
    upgrade_cost_curve: List[float]
    inflation_curve: List[float]
    currency_flow_balance: float
    simulation_steps: int
    seed: int

@dataclass
class EconomyState:
    """State of the economy at a given simulation step."""
    currency_supply: float
    price_index: float
    upgrade_cost_multiplier: float
    player_wealth: Dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
        if self.currency_supply < 0:
            raise ValueError("currency_supply cannot be negative")
        if self.price_index < 0:
            raise ValueError("price_index cannot be negative")
        if self.upgrade_cost_multiplier < 0:
            raise ValueError("upgrade_cost_multiplier cannot be negative")
        for pid, wealth in self.player_wealth.items():
            if wealth < 0:
                raise ValueError(f"Player {pid} wealth cannot be negative")