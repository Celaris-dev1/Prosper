"""Main entry point for balance validation.

Runs Monte Carlo simulations and produces a balance report.
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, Optional

from .simulator import MonteCarloSimulator, ShipStats, WeaponStats
from .analyzer import BalanceAnalyzer, BalanceReport


def _parse_weapon_config(config: Dict[str, Any]) -> WeaponStats:
    """Parse weapon config dict into WeaponStats."""
    return WeaponStats(
        damage=float(config.get("damage", 10.0)),
        fire_rate=float(config.get("fire_rate", 2.0)),
        projectile_speed=float(config.get("projectile_speed", 500.0)),
        spread=float(config.get("spread", 0.0)),
    )


def _parse_ship_config(config: Dict[str, Any]) -> ShipStats:
    """Parse ship config dict into ShipStats."""
    weapon_config = config.get("weapon", {})
    return ShipStats(
        max_health=float(config.get("max_health", 100.0)),
        max_speed=float(config.get("max_speed", 300.0)),
        acceleration=float(config.get("acceleration", 200.0)),
        turn_rate=float(config.get("turn_rate", 3.0)),
        weapon=_parse_weapon_config(weapon_config),
    )


def validate_balance(
    player_config: Dict[str, Any],
    enemy_config: Dict[str, Any],
    num_simulations: int = 100,
    seed: Optional[int] = None,
    ttk_lower_bound: float = 2.0,
    ttk_upper_bound: float = 20.0,
    win_rate_lower_bound: float = 0.4,
    win_rate_upper_bound: float = 0.6,
) -> BalanceReport:
    """Run balance validation and return a report.

    Args:
        player_config: Dict with player ship stats.
        enemy_config: Dict with enemy ship stats.
        num_simulations: Number of Monte Carlo runs.
        seed: Base seed for reproducibility.
        ttk_lower_bound: Minimum acceptable average TTK.
        ttk_upper_bound: Maximum acceptable average TTK.
        win_rate_lower_bound: Minimum acceptable player win rate.
        win_rate_upper_bound: Maximum acceptable player win rate.

    Returns:
        BalanceReport with analysis results.
    """
    # Validate inputs
    if num_simulations <= 0:
        raise ValueError("num_simulations must be positive")
    if ttk_lower_bound <= 0 or ttk_upper_bound <= ttk_lower_bound:
        raise ValueError("Invalid TTK bounds")
    if not (0 <= win_rate_lower_bound < win_rate_upper_bound <= 1):
        raise ValueError("Invalid win rate bounds")

    player_stats = _parse_ship_config(player_config)
    enemy_stats = _parse_ship_config(enemy_config)

    # We need a player controller factory. For now, we use a dummy controller
    # that just thrusts forward and fires. In a real integration, this would
    # be provided by the player_controller module.
    from player_controller import PlayerController  # type: ignore

    class DummyController(PlayerController):
        def get_action(self, state: Dict[str, Any]) -> Dict[str, Any]:
            return {"thrust": 1.0, "turn": 0.0, "fire": True}

    def controller_factory() -> PlayerController:
        return DummyController()

    simulator = MonteCarloSimulator(
        player_controller_factory=controller_factory,
        player_stats=player_stats,
        enemy_stats=enemy_stats,
        num_simulations=num_simulations,
        seed=seed,
    )
    results = simulator.run()

    analyzer = BalanceAnalyzer(
        ttk_lower_bound=ttk_lower_bound,
        ttk_upper_bound=ttk_upper_bound,
        win_rate_lower_bound=win_rate_lower_bound,
        win_rate_upper_bound=win_rate_upper_bound,
    )
    return analyzer.analyze(results)


def main(argv: Optional[list] = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Nebula Drift balance validator")
    parser.add_argument("--player-config", required=True, help="JSON file with player ship stats")
    parser.add_argument("--enemy-config", required=True, help="JSON file with enemy ship stats")
    parser.add_argument("--num-simulations", type=int, default=100, help="Number of simulations")
    parser.add_argument("--seed", type=int, default=None, help="Base seed")
    parser.add_argument("--ttk-lower", type=float, default=2.0, help="Min TTK bound")
    parser.add_argument("--ttk-upper", type=float, default=20.0, help="Max TTK bound")
    parser.add_argument("--win-rate-lower", type=float, default=0.4, help="Min win rate")
    parser.add_argument("--win-rate-upper", type=float, default=0.6, help="Max win rate")
    parser.add_argument("--output", type=str, default=None, help="Output JSON file (default stdout)")
    args = parser.parse_args(argv)

    # Load configs
    try:
        with open(args.player_config, "r") as f:
            player_config = json.load(f)
        with open(args.enemy_config, "r") as f:
            enemy_config = json.load(f)
    except (IOError, json.JSONDecodeError) as e:
        print(f"Error loading config: {e}", file=sys.stderr)
        return 1

    try:
        report = validate_balance(
            player_config=player_config,
            enemy_config=enemy_config,
            num_simulations=args.num_simulations,
            seed=args.seed,
            ttk_lower_bound=args.ttk_lower,
            ttk_upper_bound=args.ttk_upper,
            win_rate_lower_bound=args.win_rate_lower,
            win_rate_upper_bound=args.win_rate_upper,
        )
    except ValueError as e:
        print(f"Validation error: {e}", file=sys.stderr)
        return 1

    # Serialize report (exclude raw results for brevity)
    report_dict = {
        "win_rate": report.win_rate,
        "avg_ttk": report.avg_ttk,
        "std_ttk": report.std_ttk,
        "ttk_percentiles": report.ttk_percentiles,
        "dominant_strategy_flags": report.dominant_strategy_flags,
        "ttk_outlier_flags": report.ttk_outlier_flags,
        "progression_flags": report.progression_flags,
    }

    output_json = json.dumps(report_dict, indent=2)
    if args.output:
        with open(args.output, "w") as f:
            f.write(output_json)
    else:
        print(output_json)

    return 0


if __name__ == "__main__":
    sys.exit(main())