"""Balance Validator - Monte Carlo combat simulation and analysis for Celaris."""

from .simulator import (
    DamageType,
    DefenseType,
    Weapon,
    Ship,
    CombatResult,
    simulate_combat,
    default_ship,
    default_weapon,
)
from .analyzer import (
    run_monte_carlo,
    detect_dominant_strategies,
    detect_ttk_outliers,
    analyze_progression_pacing,
)

__all__ = [
    "DamageType",
    "DefenseType",
    "Weapon",
    "Ship",
    "CombatResult",
    "simulate_combat",
    "default_ship",
    "default_weapon",
    "run_monte_carlo",
    "detect_dominant_strategies",
    "detect_ttk_outliers",
    "analyze_progression_pacing",
]