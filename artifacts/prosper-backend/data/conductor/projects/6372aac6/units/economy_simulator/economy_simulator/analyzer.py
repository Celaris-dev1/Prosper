"""Analysis utilities for economy simulation results."""

from __future__ import annotations

from typing import Dict, List, Tuple

from .models import CurrencyType, SimulationResult, TrialResult


def compute_inflation_curves(
    result: SimulationResult,
) -> Dict[int, List[float]]:
    """Compute average upgrade cost over time across all trials.

    Returns a dict mapping step index to average cost.
    """
    if not result.trials:
        return {}
    num_steps = result.config.simulation_steps
    avg_curve: List[float] = [0.0] * num_steps
    for trial in result.trials:
        for step, cost in enumerate(trial.price_history):
            avg_curve[step] += cost
    for step in range(num_steps):
        avg_curve[step] /= len(result.trials)
    return {step: cost for step, cost in enumerate(avg_curve)}


def validate_currency_flow(
    result: SimulationResult,
    tolerance: float = 1e-6,
) -> Dict[CurrencyType, bool]:
    """Validate that total currency is conserved (or follows configured flow).

    For each currency type, checks that the final total equals the initial total
    plus any net mint/burn over the simulation, within a tolerance.

    Returns a dict mapping currency type to a boolean indicating validity.
    """
    config = result.config
    initial_totals = {
        ctype: amount * config.num_players
        for ctype, amount in config.initial_currency.items()
    }
    net_flow = {
        ctype: (rate * config.simulation_steps * config.num_players)
        for ctype, rate in (config.currency_flow or {}).items()
    }

    validity: Dict[CurrencyType, bool] = {}
    for ctype in CurrencyType:
        expected = initial_totals.get(ctype, 0.0) + net_flow.get(ctype, 0.0)
        # Average final total across trials
        actual = 0.0
        for trial in result.trials:
            actual += trial.total_currency.get(ctype, 0.0)
        actual /= len(result.trials) if result.trials else 1.0
        validity[ctype] = abs(actual - expected) <= tolerance
    return validity


def summarize_results(result: SimulationResult) -> Dict[str, object]:
    """Produce a human-readable summary of simulation results."""
    summary: Dict[str, object] = {
        "num_trials": result.num_trials,
        "average_upgrade_purchases": result.get_average_upgrade_purchases(),
        "aggregate_currency": result.get_aggregate_currency(),
        "inflation_curves": compute_inflation_curves(result),
        "currency_flow_valid": validate_currency_flow(result),
    }
    return summary