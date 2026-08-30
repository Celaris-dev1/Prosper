import random
import math
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

# -----------------------------------------------------------------------------
# Constants for economy simulation
# -----------------------------------------------------------------------------
INITIAL_CURRENCY = 1000.0            # Starting currency for each player
WEEKLY_EARNING_BASE = 50.0           # Base currency earned per week
WEEKLY_EARNING_VARIANCE = 20.0       # Random variance in weekly earnings
UPGRADE_COST_BASE = 200.0            # Base cost of first upgrade
UPGRADE_COST_GROWTH = 1.15           # Exponential growth factor per upgrade level
UPGRADE_FREQUENCY = 0.3              # Probability a player buys an upgrade in a week
MAX_UPGRADE_LEVEL = 20               # Maximum upgrade level a player can reach
INFLATION_ANNUAL_RATE = 0.05         # Annual inflation rate applied to upgrade costs
WEEKS_PER_YEAR = 52                  # For inflation calculation

# -----------------------------------------------------------------------------
# Data structures
# -----------------------------------------------------------------------------
@dataclass
class PlayerState:
    """Tracks a single player's currency and upgrade level during simulation."""
    currency: float = INITIAL_CURRENCY
    upgrade_level: int = 0

@dataclass
class SimulationResult:
    """Aggregate results from a single simulation run."""
    average_currency: float = 0.0
    median_currency: float = 0.0
    currency_stddev: float = 0.0
    average_upgrade_level: float = 0.0
    max_upgrade_level: int = 0
    inflation_index: float = 1.0   # 1.0 = no inflation, >1 = inflation
    total_currency_in_circulation: float = 0.0
    bankrupt_players: int = 0      # players with currency <= 0
    stable: bool = False

@dataclass
class MonteCarloSummary:
    """Summary across multiple simulation runs."""
    runs: int = 0
    avg_currency_mean: float = 0.0
    avg_currency_stddev: float = 0.0
    inflation_mean: float = 0.0
    inflation_stddev: float = 0.0
    bankruptcy_rate: float = 0.0
    stable_rate: float = 0.0

# -----------------------------------------------------------------------------
# Simulation engine
# -----------------------------------------------------------------------------
def simulate_economy(
    num_players: int,
    num_weeks: int,
    seed: Optional[int] = None
) -> SimulationResult:
    """
    Run a single Monte Carlo simulation of the in‑game economy.

    Args:
        num_players: Number of active players (>0).
        num_weeks:   Number of weeks to simulate (>0).
        seed:        Optional random seed for reproducibility.

    Returns:
        SimulationResult with aggregated metrics.

    Raises:
        ValueError: If inputs are not positive integers.
    """
    # --- Input validation ---------------------------------------------------
    if not isinstance(num_players, int) or num_players <= 0:
        raise ValueError("num_players must be a positive integer")
    if not isinstance(num_weeks, int) or num_weeks <= 0:
        raise ValueError("num_weeks must be a positive integer")

    rng = random.Random(seed)

    # Initialize player states
    players = [PlayerState() for _ in range(num_players)]

    # Track cumulative inflation factor
    inflation_factor = 1.0

    # Weekly simulation loop
    for week in range(num_weeks):
        # Apply inflation to upgrade costs (based on annual rate)
        # Inflation is applied at the start of each week
        inflation_factor *= (1.0 + INFLATION_ANNUAL_RATE / WEEKS_PER_YEAR)

        for player in players:
            # Earn currency with random variance
            player.currency += rng.uniform(
                WEEKLY_EARNING_BASE - WEEKLY_EARNING_VARIANCE,
                WEEKLY_EARNING_BASE + WEEKLY_EARNING_VARIANCE
            )

            # Attempt to buy an upgrade
            if player.upgrade_level < MAX_UPGRADE_LEVEL and rng.random() < UPGRADE_FREQUENCY:
                # Cost = base * growth^level * inflation
                cost = UPGRADE_COST_BASE * (UPGRADE_COST_GROWTH ** player.upgrade_level) * inflation_factor
                if player.currency >= cost:
                    player.currency -= cost
                    player.upgrade_level += 1

            # Prevent negative currency (bankruptcy)
            if player.currency < 0:
                player.currency = 0.0

    # --- Compute aggregate metrics ------------------------------------------
    currencies = [p.currency for p in players]
    upgrade_levels = [p.upgrade_level for p in players]

    avg_currency = sum(currencies) / num_players
    sorted_currencies = sorted(currencies)
    median_currency = sorted_currencies[num_players // 2] if num_players % 2 == 1 else \
        (sorted_currencies[num_players // 2 - 1] + sorted_currencies[num_players // 2]) / 2.0

    variance = sum((c - avg_currency) ** 2 for c in currencies) / num_players
    stddev = math.sqrt(variance)

    avg_upgrade = sum(upgrade_levels) / num_players

    total_currency = sum(currencies)
    bankrupt = sum(1 for c in currencies if c <= 0.0)

    result = SimulationResult(
        average_currency=avg_currency,
        median_currency=median_currency,
        currency_stddev=stddev,
        average_upgrade_level=avg_upgrade,
        max_upgrade_level=max(upgrade_levels),
        inflation_index=inflation_factor,
        total_currency_in_circulation=total_currency,
        bankrupt_players=bankrupt,
        stable=validate_stability(avg_currency, stddev, inflation_factor, bankrupt, num_players)
    )
    return result

# -----------------------------------------------------------------------------
# Stability validation
# -----------------------------------------------------------------------------
def validate_stability(
    avg_currency: float,
    currency_stddev: float,
    inflation_factor: float,
    bankrupt_players: int,
    num_players: int
) -> bool:
    """
    Heuristic to determine if a simulation run is economically stable.

    Criteria:
        - Average currency is above a minimum threshold (e.g., > 0).
        - Currency standard deviation is not excessive relative to average.
        - Inflation is within a tolerance (e.g., < 10% annualized).
        - Bankruptcy rate is below 5%.
    """
    if avg_currency <= 0:
        return False
    if currency_stddev > 3.0 * avg_currency:  # high volatility
        return False
    # Annualized inflation from weekly factor
    annualized_inflation = inflation_factor ** WEEKS_PER_YEAR - 1.0
    if annualized_inflation > 0.10:  # >10% annual inflation
        return False
    bankruptcy_rate = bankrupt_players / num_players
    if bankruptcy_rate > 0.05:
        return False
    return True

# -----------------------------------------------------------------------------
# Monte Carlo runner
# -----------------------------------------------------------------------------
def run_monte_carlo(
    num_simulations: int,
    num_players: int,
    num_weeks: int,
    seed: Optional[int] = None
) -> MonteCarloSummary:
    """
    Run multiple simulations and aggregate results.

    Args:
        num_simulations: Number of independent runs (>0).
        num_players:     Players per simulation (>0).
        num_weeks:       Weeks per simulation (>0).
        seed:            Optional base seed; each run uses seed + i.

    Returns:
        MonteCarloSummary with averages and standard deviations.
    """
    # Input validation
    if not isinstance(num_simulations, int) or num_simulations <= 0:
        raise ValueError("num_simulations must be a positive integer")
    if not isinstance(num_players, int) or num_players <= 0:
        raise ValueError("num_players must be a positive integer")
    if not isinstance(num_weeks, int) or num_weeks <= 0:
        raise ValueError("num_weeks must be a positive integer")

    results: List[SimulationResult] = []
    for i in range(num_simulations):
        run_seed = (seed + i) if seed is not None else None
        results.append(simulate_economy(num_players, num_weeks, seed=run_seed))

    # Aggregate
    avg_currencies = [r.average_currency for r in results]
    inflations = [r.inflation_index for r in results]
    bankrupt_rates = [r.bankrupt_players / num_players for r in results]
    stable_flags = [r.stable for r in results]

    mean_avg_currency = sum(avg_currencies) / num_simulations
    var_avg_currency = sum((c - mean_avg_currency) ** 2 for c in avg_currencies) / num_simulations
    std_avg_currency = math.sqrt(var_avg_currency)

    mean_inflation = sum(inflations) / num_simulations
    var_inflation = sum((i - mean_inflation) ** 2 for i in inflations) / num_simulations
    std_inflation = math.sqrt(var_inflation)

    bankruptcy_rate = sum(bankrupt_rates) / num_simulations
    stable_rate = sum(stable_flags) / num_simulations

    return MonteCarloSummary(
        runs=num_simulations,
        avg_currency_mean=mean_avg_currency,
        avg_currency_stddev=std_avg_currency,
        inflation_mean=mean_inflation,
        inflation_stddev=std_inflation,
        bankruptcy_rate=bankruptcy_rate,
        stable_rate=stable_rate
    )

# -----------------------------------------------------------------------------
# Convenience function for quick validation
# -----------------------------------------------------------------------------
def validate_economy_parameters(
    num_players: int = 100,
    num_weeks: int = 104,
    num_simulations: int = 10,
    seed: Optional[int] = 42
) -> MonteCarloSummary:
    """
    High‑level API to run a full Monte Carlo validation of the economy.
    Useful for CI checks or manual tuning.
    """
    return run_monte_carlo(num_simulations, num_players, num_weeks, seed=seed)

# -----------------------------------------------------------------------------
# Usage example (commented)
# -----------------------------------------------------------------------------
# if __name__ == "__main__":
#     # Run a quick simulation
#     result = simulate_economy(num_players=50, num_weeks=52, seed=123)
#     print(f"Average currency: {result.average_currency:.2f}")
#     print(f"Stable: {result.stable}")
#
#     # Run a Monte Carlo validation
#     summary = validate_economy_parameters()
#     print(f"Stable rate: {summary.stable_rate:.2%}")
#     print(f"Inflation mean: {summary.inflation_mean:.4f}")