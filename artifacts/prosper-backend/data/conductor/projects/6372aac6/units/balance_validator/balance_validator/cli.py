"""Command-line interface for balance validation."""

from __future__ import annotations

import argparse
import json
import random
import sys
from typing import List

from .simulator import Ship, ShipClass, DamageType, MonteCarloSimulator
from .analyzers import (
    detect_dominant_strategies,
    detect_ttk_outliers,
    detect_progression_pacing_issues,
)


def build_default_fleet() -> List[Ship]:
    """Create a sample fleet for demonstration/testing."""
    return [
        Ship(
            name="Frigate Mk1",
            ship_class=ShipClass.FRIGATE,
            shields=100,
            armor=50,
            hull=50,
            kinetic_resist=0.2,
            energy_resist=0.1,
            explosive_resist=0.3,
            weapon_damage=10,
            weapon_type=DamageType.KINETIC,
            fire_rate=2.0,
            accuracy=0.8,
            tier=1,
        ),
        Ship(
            name="Destroyer Mk1",
            ship_class=ShipClass.DESTROYER,
            shields=150,
            armor=80,
            hull=70,
            kinetic_resist=0.3,
            energy_resist=0.2,
            explosive_resist=0.4,
            weapon_damage=15,
            weapon_type=DamageType.ENERGY,
            fire_rate=1.5,
            accuracy=0.75,
            tier=1,
        ),
        Ship(
            name="Cruiser Mk2",
            ship_class=ShipClass.CRUISER,
            shields=250,
            armor=120,
            hull=100,
            kinetic_resist=0.4,
            energy_resist=0.3,
            explosive_resist=0.5,
            weapon_damage=20,
            weapon_type=DamageType.EXPLOSIVE,
            fire_rate=1.0,
            accuracy=0.7,
            tier=2,
        ),
        Ship(
            name="Battleship Mk2",
            ship_class=ShipClass.BATTLESHIP,
            shields=400,
            armor=200,
            hull=150,
            kinetic_resist=0.5,
            energy_resist=0.4,
            explosive_resist=0.6,
            weapon_damage=30,
            weapon_type=DamageType.KINETIC,
            fire_rate=0.8,
            accuracy=0.65,
            tier=2,
        ),
        Ship(
            name="Carrier Mk3",
            ship_class=ShipClass.CARRIER,
            shields=600,
            armor=300,
            hull=250,
            kinetic_resist=0.6,
            energy_resist=0.5,
            explosive_resist=0.7,
            weapon_damage=40,
            weapon_type=DamageType.ENERGY,
            fire_rate=0.6,
            accuracy=0.6,
            tier=3,
        ),
        Ship(
            name="Mother Ship Mk3",
            ship_class=ShipClass.MOTHER_SHIP,
            shields=1000,
            armor=500,
            hull=400,
            kinetic_resist=0.7,
            energy_resist=0.6,
            explosive_resist=0.8,
            weapon_damage=60,
            weapon_type=DamageType.EXPLOSIVE,
            fire_rate=0.5,
            accuracy=0.55,
            tier=3,
        ),
    ]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Balance Validator - Monte Carlo combat simulation and analysis."
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=500,
        help="Number of Monte Carlo iterations per matchup (default: 500)",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Random seed for reproducibility",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rng = random.Random(args.seed)
    simulator = MonteCarloSimulator(rng)
    fleet = build_default_fleet()

    dominant = detect_dominant_strategies(fleet, simulator, args.iterations)
    ttk_outliers = detect_ttk_outliers(fleet, simulator, args.iterations)
    pacing_issues = detect_progression_pacing_issues(fleet, simulator, args.iterations)

    result = {
        "dominant_strategies": dominant,
        "ttk_outliers": ttk_outliers,
        "progression_pacing_issues": pacing_issues,
    }

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("=== Balance Validation Report ===")
        print("\nDominant Strategies:")
        if dominant:
            for d in dominant:
                print(f"  {d['ship']} ({d['class']}) avg win rate: {d['avg_win_rate']:.2%}")
        else:
            print("  None detected")

        print("\nTTK Outliers:")
        if ttk_outliers:
            for o in ttk_outliers:
                print(f"  {o['attacker']} vs {o['defender']}: TTK={o['ttk']:.2f}s (z={o['z_score']:.2f}, {o['direction']})")
        else:
            print("  None detected")

        print("\nProgression Pacing Issues:")
        if pacing_issues:
            for p in pacing_issues:
                print(f"  Tier {p['lower_tier']} vs Tier {p['higher_tier']}: high win rate {p['avg_win_rate_high']:.2%}")
        else:
            print("  None detected")

    return 0


if __name__ == "__main__":
    sys.exit(main())