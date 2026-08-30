"""
Economy Simulator for Coop Arena Shooter v5.

Performs Monte Carlo simulations to validate:
- Currency flow (earn vs spend balance)
- Upgrade pricing (affordability curve)
- Inflation curves (price scaling over time)

Uses only standard library (random, dataclasses, statistics) for portability.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Tuple
import random
import statistics
import math
import json
import sys

# ----------------------------------------------------------------------
# Configuration
# ----------------------------------------------------------------------

@dataclass
class EconomyConfig:
    """Parameters controlling the simulation."""
    initial_balance: float = 100.0
    currency_per_kill: float = 10.0
    kills_per_step: float = 2.0
    upgrade_base_cost: float = 50.0
    upgrade_cost_multiplier: float = 1.15
    max_upgrade_level: int = 10
    inflation_rate: float = 0.02       # per step
    steps_per_run: int = 100
    simulation_runs: int = 1000
    seed: int = 42
    # Validation thresholds
    max_balance_ratio: float = 5.0     # max balance / initial balance before considered too rich
    min_balance_ratio: float = -0.1    # allow small negative buffer, else fail
    upgrade_affordability_threshold: float = 0.7  # must be able to afford next upgrade 70% of time
    inflation_max: float = 0.05        # max allowed inflation per step

    def validate(self) -> None:
        """Sanity checks on config values."""
        if self.simulation_runs <= 0:
            raise ValueError("simulation_runs must be positive")
        if self.steps_per_run <= 0:
            raise ValueError("steps_per_run must be positive")
        if self.currency_per_kill <= 0:
            raise ValueError("currency_per_kill must be positive")
        if self.upgrade_base_cost <= 0:
            raise ValueError("upgrade_base_cost must be positive")
        if not (0 < self.upgrade_cost_multiplier <= 2):
            raise ValueError("upgrade_cost_multiplier must be in (0,2]")
        if not (0 <= self.inflation_rate < self.inflation_max):
            raise ValueError(f"inflation_rate must be in [0, {self.inflation_max})")
        if self.max_balance_ratio <= 0:
            raise ValueError("max_balance_ratio must be positive")
        if self.min_balance_ratio > 0:
            raise ValueError("min_balance_ratio must be non-positive")

# ----------------------------------------------------------------------
# Simulation Core
# ----------------------------------------------------------------------

class EconomySimulator:
    """Runs Monte Carlo simulations and produces validation metrics."""

    def __init__(self, config: EconomyConfig):
        self.config = config
        self.config.validate()
        self.rng = random.Random(config.seed)
        self.results: List[List[float]] = []  # per run, balance per step

    def _simulate_single_run(self) -> List[float]:
        """Simulate one player's economy over time."""
        balance = self.config.initial_balance
        upgrade_level = 0
        balances = [balance]

        for step in range(self.config.steps_per_run):
            # Earn currency
            kills = self.rng.gauss(self.config.kills_per_step, 0.5)
            kills = max(0.0, kills)
            earned = kills * self.config.currency_per_kill
            balance += earned

            # Try to upgrade if possible
            if upgrade_level < self.config.max_upgrade_level:
                cost = self.config.upgrade_base_cost * (self.config.upgrade_cost_multiplier ** upgrade_level)
                # Apply inflation to cost
                cost *= (1.0 + self.config.inflation_rate) ** step
                if balance >= cost:
                    balance -= cost
                    upgrade_level += 1

            balances.append(balance)

        return balances

    def run(self) -> Dict[str, Any]:
        """Execute all simulation runs and compute metrics."""
        self.results = []
        for _ in range(self.config.simulation_runs):
            self.results.append(self._simulate_single_run())

        # Aggregate metrics
        final_balances = [run[-1] for run in self.results]
        max_balances = [max(run) for run in self.results]
        min_balances = [min(run) for run in self.results]

        return {
            "final_balance_mean": statistics.mean(final_balances),
            "final_balance_std": statistics.stdev(final_balances) if len(final_balances) > 1 else 0.0,
            "max_balance_mean": statistics.mean(max_balances),
            "min_balance_mean": statistics.mean(min_balances),
            "negative_balance_runs": sum(1 for b in final_balances if b < 0),
            "upgrade_affordability": self._compute_upgrade_affordability(),
            "inflation_observed": self._compute_inflation(),
        }

    def _compute_upgrade_affordability(self) -> float:
        """Fraction of steps where player could afford next upgrade."""
        affordable = 0
        total = 0
        for run in self.results:
            upgrade_level = 0
            for step, balance in enumerate(run[:-1]):
                if upgrade_level < self.config.max_upgrade_level:
                    cost = self.config.upgrade_base_cost * (self.config.upgrade_cost_multiplier ** upgrade_level)
                    cost *= (1.0 + self.config.inflation_rate) ** step
                    if balance >= cost:
                        affordable += 1
                    total += 1
                    upgrade_level += 1  # assume they upgrade if affordable
        return affordable / total if total > 0 else 0.0

    def _compute_inflation(self) -> float:
        """Estimate inflation as average cost increase per step."""
        # Use final upgrade cost vs initial
        initial_cost = self.config.upgrade_base_cost
        final_cost = self.config.upgrade_base_cost * (self.config.upgrade_cost_multiplier ** self.config.max_upgrade_level)
        # Approximate per-step inflation from cost growth
        steps = self.config.steps_per_run
        if steps > 0:
            return (final_cost / initial_cost) ** (1.0 / steps) - 1.0
        return 0.0

    def validate(self) -> Dict[str, bool]:
        """Run validation checks against thresholds."""
        metrics = self.run()
        ok = True
        issues = []

        # Balance checks
        if metrics["min_balance_mean"] < self.config.min_balance_ratio * self.config.initial_balance:
            ok = False
            issues.append("Average minimum balance below allowed negative threshold")

        if metrics["max_balance_mean"] > self.config.max_balance_ratio * self.config.initial_balance:
            ok = False
            issues.append("Average maximum balance exceeds allowed ratio")

        # Upgrade affordability
        if metrics["upgrade_affordability"] < self.config.upgrade_affordability_threshold:
            ok = False
            issues.append("Upgrade affordability below threshold")

        # Inflation
        if metrics["inflation_observed"] > self.config.inflation_max:
            ok = False
            issues.append("Inflation rate exceeds maximum allowed")

        return {"valid": ok, "issues": issues, "metrics": metrics}

# ----------------------------------------------------------------------
# Utility / Reporting
# ----------------------------------------------------------------------

def generate_report(config: EconomyConfig, output_path: str = None) -> str:
    """Generate a human-readable report of the simulation."""
    sim = EconomySimulator(config)
    result = sim.validate()
    report_lines = [
        "Economy Simulation Report",
        "=========================",
        f"Config: {json.dumps(config.__dict__, indent=2)}",
        "",
        "Validation Result: " + ("PASS" if result["valid"] else "FAIL"),
        "Issues: " + ("None" if not result["issues"] else "; ".join(result["issues"])),
        "",
        "Metrics:",
        f"  Final balance mean: {result['metrics']['final_balance_mean']:.2f}",
        f"  Final balance std: {result['metrics']['final_balance_std']:.2f}",
        f"  Max balance mean: {result['metrics']['max_balance_mean']:.2f}",
        f"  Min balance mean: {result['metrics']['min_balance_mean']:.2f}",
        f"  Negative balance runs: {result['metrics']['negative_balance_runs']}",
        f"  Upgrade affordability: {result['metrics']['upgrade_affordability']:.2%}",
        f"  Observed inflation: {result['metrics']['inflation_observed']:.2%}",
    ]
    report = "\n".join(report_lines)

    if output_path:
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(report)
    return report

# ----------------------------------------------------------------------
# CLI Entry Point
# ----------------------------------------------------------------------

def main(argv: List[str]) -> int:
    """Command-line interface for running simulations."""
    import argparse
    parser = argparse.ArgumentParser(description="Coop Arena Shooter Economy Simulator")
    parser.add_argument("--config", type=str, help="Path to JSON config file (optional)")
    parser.add_argument("--output", type=str, help="Output report file (optional)")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    args = parser.parse_args(argv)

    config = EconomyConfig(seed=args.seed)
    if args.config:
        with open(args.config, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Override defaults with provided values
        for key, value in data.items():
            if hasattr(config, key):
                setattr(config, key, value)
            else:
                print(f"Warning: unknown config key '{key}'", file=sys.stderr)

    try:
        report = generate_report(config, args.output)
        print(report)
        # Return 0 if valid, 1 if invalid
        sim = EconomySimulator(config)
        result = sim.validate()
        return 0 if result["valid"] else 1
    except (ValueError, OSError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2

# ----------------------------------------------------------------------
# Unit Tests (run with `python economy_simulator.py --test`)
# ----------------------------------------------------------------------

def _run_tests() -> None:
    """Simple built-in tests for validation logic."""
    print("Running unit tests...")

    # Test config validation
    try:
        EconomyConfig(inflation_rate=0.1)  # too high
        assert False, "Should have raised ValueError"
    except ValueError:
        pass

    # Test simulation with deterministic seed
    cfg = EconomyConfig(simulation_runs=100, steps_per_run=50, seed=1)
    sim = EconomySimulator(cfg)
    result = sim.validate()
    assert isinstance(result["valid"], bool)
    assert "metrics" in result
    print("Basic simulation test passed")

    # Test upgrade affordability calculation
    cfg2 = EconomyConfig(
        initial_balance=1000,
        currency_per_kill=100,
        upgrade_base_cost=10,
        upgrade_cost_multiplier=1.1,
        simulation_runs=10,
        steps_per_run=10,
        seed=2
    )
    sim2 = EconomySimulator(cfg2)
    metrics = sim2.run()
    assert metrics["upgrade_affordability"] > 0.9  # should be high
    print("Upgrade affordability test passed")

    print("All tests passed.")

if __name__ == "__main__":
    if "--test" in sys.argv:
        _run_tests()
    else:
        sys.exit(main(sys.argv[1:]))