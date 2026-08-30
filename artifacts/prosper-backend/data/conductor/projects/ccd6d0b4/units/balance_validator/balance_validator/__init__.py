"""
Balance Validator service for Nebula Drift.

Provides Monte Carlo combat simulation and analysis to detect dominant
strategies, TTK outliers, and progression pacing issues.
"""

from .simulator import CombatantStats, SimulationConfig, SimulationResult, simulate_combat
from .analysis import BalanceReport, analyze_simulation, validate_balance

__all__ = [
    "CombatantStats",
    "SimulationConfig",
    "SimulationResult",
    "simulate_combat",
    "BalanceReport",
    "analyze_simulation",
    "validate_balance",
]