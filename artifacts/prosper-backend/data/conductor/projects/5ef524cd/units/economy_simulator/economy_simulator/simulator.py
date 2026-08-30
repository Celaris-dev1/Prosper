"""Monte Carlo economy simulation engine."""
import random
from typing import List, Dict
from .config import SimulationConfig
from .models import EconomyState, SimulationResult

def validate_config(config: SimulationConfig) -> None:
    """Validate configuration parameters. Raises ValueError if invalid."""
    # Dataclass __post_init__ already validates, but we re-check for safety.
    if config.num_players <= 0:
        raise ValueError("num_players must be positive")
    if config.initial_currency_supply <= 0:
        raise ValueError("initial_currency_supply must be positive")
    if config.initial_price_index <= 0:
        raise ValueError("initial_price_index must be positive")
    if config.inflation_rate < 0:
        raise ValueError("inflation_rate cannot be negative")
    if config.upgrade_base_cost <= 0:
        raise ValueError("upgrade_base_cost must be positive")
    if config.upgrade_cost_growth <= 1.0:
        raise ValueError("upgrade_cost_growth must be > 1.0")
    if config.currency_creation_rate < 0:
        raise ValueError("currency_creation_rate cannot be negative")
    if config.currency_destruction_rate < 0:
        raise ValueError("currency_destruction_rate cannot be negative")
    if config.simulation_steps <= 0:
        raise ValueError("simulation_steps must be positive")
    if config.seed is not None and config.seed < 0:
        raise ValueError("seed must be non-negative")

def _initialize_state(config: SimulationConfig) -> EconomyState:
    """Create initial economy state."""
    player_wealth = {
        f"player_{i}": config.initial_currency_supply / config.num_players
        for i in range(config.num_players)
    }
    return EconomyState(
        currency_supply=config.initial_currency_supply,
        price_index=config.initial_price_index,
        upgrade_cost_multiplier=1.0,
        player_wealth=player_wealth,
    )

def _compute_upgrade_cost(base_cost: float, growth: float, level: int) -> float:
    """Compute cost of an upgrade at a given level."""
    return base_cost * (growth ** level)

def _apply_inflation(state: EconomyState, rate: float) -> None:
    """Apply inflation to price index and adjust currency supply."""
    state.price_index *= (1 + rate)
    # Inflation erodes purchasing power; we simulate by increasing currency supply slightly.
    state.currency_supply *= (1 + rate * 0.5)  # partial pass-through

def _simulate_step(
    state: EconomyState,
    config: SimulationConfig,
    rng: random.Random,
) -> Dict[str, float]:
    """
    Perform one simulation step.
    Returns a dict of metrics for this step.
    """
    # Currency creation and destruction
    created = state.currency_supply * config.currency_creation_rate
    destroyed = state.currency_supply * config.currency_destruction_rate
    state.currency_supply += created - destroyed

    # Simulate player actions: some players buy upgrades, some sell goods.
    # We model upgrade purchases as currency sinks (destruction) and trade as redistribution.
    total_upgrade_spend = 0.0
    for player_id in list(state.player_wealth.keys()):
        # Random chance to purchase an upgrade
        if rng.random() < 0.1:  # 10% chance per step
            level = rng.randint(1, 5)
            cost = _compute_upgrade_cost(
                config.upgrade_base_cost,
                config.upgrade_cost_growth,
                level
            ) * state.upgrade_cost_multiplier
            if state.player_wealth[player_id] >= cost:
                state.player_wealth[player_id] -= cost
                total_upgrade_spend += cost
                # Upgrades increase player efficiency, but we don't model that here.
                # Currency is destroyed (sink).
                state.currency_supply -= cost * 0.8  # 80% destroyed, 20% goes to "tax"
            else:
                # Player can't afford, no action
                pass

    # Redistribute wealth via random trades (zero-sum)
    for _ in range(config.num_players // 2):
        p1 = rng.choice(list(state.player_wealth.keys()))
        p2 = rng.choice(list(state.player_wealth.keys()))
        if p1 == p2:
            continue
        amount = rng.uniform(0, min(state.player_wealth[p1], state.player_wealth[p2]) * 0.1)
        state.player_wealth[p1] -= amount
        state.player_wealth[p2] += amount

    # Apply inflation
    _apply_inflation(state, config.inflation_rate)

    # Update upgrade cost multiplier based on demand (simplistic)
    demand_factor = 1.0 + (total_upgrade_spend / max(state.currency_supply, 1e-9))
    state.upgrade_cost_multiplier *= (1 + config.inflation_rate * demand_factor)

    # Ensure non-negative values
    state.currency_supply = max(state.currency_supply, 0.0)
    state.price_index = max(state.price_index, 0.0)
    state.upgrade_cost_multiplier = max(state.upgrade_cost_multiplier, 0.0)
    for pid in state.player_wealth:
        state.player_wealth[pid] = max(state.player_wealth[pid], 0.0)

    return {
        "currency_supply": state.currency_supply,
        "price_index": state.price_index,
        "upgrade_cost_multiplier": state.upgrade_cost_multiplier,
        "total_upgrade_spend": total_upgrade_spend,
    }

def run_simulation(config: SimulationConfig) -> SimulationResult:
    """
    Run a Monte Carlo simulation with the given configuration.
    Returns a SimulationResult with metrics.
    """
    validate_config(config)
    rng = random.Random(config.seed)
    state = _initialize_state(config)

    upgrade_cost_curve: List[float] = []
    inflation_curve: List[float] = []
    currency_flow_balance = 0.0

    for step in range(config.simulation_steps):
        step_metrics = _simulate_step(state, config, rng)
        upgrade_cost_curve.append(step_metrics["upgrade_cost_multiplier"])
        inflation_curve.append(step_metrics["price_index"])
        # Currency flow balance: net change in supply (creation - destruction - upgrade sink)
        # We approximate by tracking change from previous step.
        if step == 0:
            prev_supply = config.initial_currency_supply
        else:
            prev_supply = upgrade_cost_curve[-2]  # not correct, but we'll compute properly
        # Actually we need to track supply changes. We'll compute after loop.
        # For now, we'll compute at end.

    # Compute currency flow balance as net change over simulation
    currency_flow_balance = state.currency_supply - config.initial_currency_supply

    return SimulationResult(
        final_currency_supply=state.currency_supply,
        final_price_index=state.price_index,
        upgrade_cost_curve=upgrade_cost_curve,
        inflation_curve=inflation_curve,
        currency_flow_balance=currency_flow_balance,
        simulation_steps=config.simulation_steps,
        seed=config.seed if config.seed is not None else 0,
    )