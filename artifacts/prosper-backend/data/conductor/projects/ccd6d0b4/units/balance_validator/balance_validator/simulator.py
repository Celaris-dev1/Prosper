"""
Monte Carlo combat simulation for balance validation.

Simulates repeated one-on-one encounters between a player and an enemy
using stochastic hit/damage mechanics. Records win rates and time-to-kill
(TTK) distributions.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class CombatantStats:
    """Combatant statistics that affect simulation."""

    health: float
    damage: float
    fire_rate: float  # shots per second
    accuracy: float  # 0.0 to 1.0
    crit_chance: float = 0.0  # 0.0 to 1.0
    crit_multiplier: float = 2.0

    def __post_init__(self) -> None:
        """Validate stat ranges."""
        if self.health <= 0:
            raise ValueError("health must be positive")
        if self.damage <= 0:
            raise ValueError("damage must be positive")
        if self.fire_rate <= 0:
            raise ValueError("fire_rate must be positive")
        if not 0.0 <= self.accuracy <= 1.0:
            raise ValueError("accuracy must be between 0 and 1")
        if not 0.0 <= self.crit_chance <= 1.0:
            raise ValueError("crit_chance must be between 0 and 1")
        if self.crit_multiplier <= 0:
            raise ValueError("crit_multiplier must be positive")


@dataclass(frozen=True)
class SimulationConfig:
    """Configuration for a Monte Carlo simulation run."""

    player_stats: CombatantStats
    enemy_stats: CombatantStats
    num_simulations: int = 1000
    time_step: float = 0.1  # seconds per simulation tick
    max_time: float = 60.0  # maximum encounter duration in seconds
    random_seed: Optional[int] = None

    def __post_init__(self) -> None:
        """Validate configuration values."""
        if self.num_simulations <= 0:
            raise ValueError("num_simulations must be positive")
        if self.time_step <= 0:
            raise ValueError("time_step must be positive")
        if self.max_time <= 0:
            raise ValueError("max_time must be positive")
        if self.random_seed is not None and not isinstance(self.random_seed, int):
            raise TypeError("random_seed must be an integer or None")


@dataclass
class SimulationResult:
    """Aggregated results from a simulation run."""

    player_wins: int = 0
    enemy_wins: int = 0
    player_ttk: list[float] = field(default_factory=list)  # TTK when player wins
    enemy_ttk: list[float] = field(default_factory=list)  # TTK when enemy wins
    timeouts: int = 0  # encounters that reached max_time without a kill

    @property
    def total_encounters(self) -> int:
        return self.player_wins + self.enemy_wins + self.timeouts

    @property
    def player_win_rate(self) -> float:
        if self.total_encounters == 0:
            return 0.0
        return self.player_wins / self.total_encounters

    @property
    def enemy_win_rate(self) -> float:
        if self.total_encounters == 0:
            return 0.0
        return self.enemy_wins / self.total_encounters


def _simulate_single_encounter(
    player: CombatantStats,
    enemy: CombatantStats,
    time_step: float,
    max_time: float,
    rng: random.Random,
) -> tuple[Optional[str], float]:
    """
    Simulate one encounter.

    Returns (winner, ttk) where winner is 'player', 'enemy', or None for timeout.
    TTK is the time when the winner's opponent reached 0 health.
    """
    player_health = player.health
    enemy_health = enemy.health
    t = 0.0

    while t < max_time:
        t += time_step

        # Player fires
        if rng.random() < player.accuracy:
            damage = player.damage
            if rng.random() < player.crit_chance:
                damage *= player.crit_multiplier
            enemy_health -= damage
            if enemy_health <= 0:
                return "player", t

        # Enemy fires
        if rng.random() < enemy.accuracy:
            damage = enemy.damage
            if rng.random() < enemy.crit_chance:
                damage *= enemy.crit_multiplier
            player_health -= damage
            if player_health <= 0:
                return "enemy", t

    return None, max_time


def simulate_combat(config: SimulationConfig) -> SimulationResult:
    """
    Run Monte Carlo simulation according to config.

    Returns aggregated results.
    """
    rng = random.Random(config.random_seed)
    result = SimulationResult()

    for _ in range(config.num_simulations):
        winner, ttk = _simulate_single_encounter(
            config.player_stats,
            config.enemy_stats,
            config.time_step,
            config.max_time,
            rng,
        )
        if winner == "player":
            result.player_wins += 1
            result.player_ttk.append(ttk)
        elif winner == "enemy":
            result.enemy_wins += 1
            result.enemy_ttk.append(ttk)
        else:
            result.timeouts += 1

    return result