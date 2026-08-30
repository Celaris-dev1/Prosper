"""
State management for Balance Validator.
Tracks current simulation state and results.
"""
from dataclasses import dataclass, field
from typing import List, Dict, Any

@dataclass
class SimulationResult:
    """Result of a Monte Carlo simulation."""
    loadout_a: Dict[str, Any]
    loadout_b: Dict[str, Any]
    iterations: int
    win_rate_a: float
    win_rate_b: float
    avg_ttk_a: float
    avg_ttk_b: float
    std_ttk_a: float
    std_ttk_b: float
    ttk_distribution_a: List[float] = field(default_factory=list)
    ttk_distribution_b: List[float] = field(default_factory=list)

@dataclass
class BalanceValidatorState:
    """Current state of the validator."""
    current_simulation: SimulationResult | None = None
    simulation_history: List[SimulationResult] = field(default_factory=list)
    dominant_strategies: List[Dict[str, Any]] = field(default_factory=list)
    ttk_outliers: List[Dict[str, Any]] = field(default_factory=list)
    progression_issues: List[Dict[str, Any]] = field(default_factory=list)

    def reset(self) -> None:
        """Reset state to defaults."""
        self.current_simulation = None
        self.simulation_history.clear()
        self.dominant_strategies.clear()
        self.ttk_outliers.clear()
        self.progression_issues.clear()