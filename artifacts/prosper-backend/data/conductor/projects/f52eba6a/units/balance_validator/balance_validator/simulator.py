"""Monte Carlo combat simulation engine.

Simulates many random player-vs-enemy encounters to gather TTK and win-rate data.
Uses the player_controller module for base stats (dependency).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from enum import Enum
from typing import Callable, Optional

# Dependency on player_controller (already built). We use its classes for stats.
from player_controller import PlayerController, Enemy  # type: ignore


class Action(Enum):
    """Possible combat actions."""

    SHOOT = "shoot"
    SLAM = "slam"
    DODGE = "dodge"


@dataclass
class Combatant:
    """Combatant stats snapshot."""

    health: float
    attack: float
    defense: float
    speed: float
    name: str = "combatant"

    @classmethod
    def from_player(cls, player: PlayerController) -> "Combatant":
        """Extract stats from a PlayerController instance."""
        # Assume PlayerController exposes these attributes.
        return cls(
            health=player.health,
            attack=player.attack,
            defense=player.defense,
            speed=player.speed,
            name="player",
        )

    @classmethod
    def from_enemy(cls, enemy: Enemy) -> "Combatant":
        """Extract stats from an Enemy instance."""
        return cls(
            health=enemy.health,
            attack=enemy.attack,
            defense=enemy.defense,
            speed=enemy.speed,
            name="enemy",
        )


@dataclass
class SimulationConfig:
    """Configuration for the simulation."""

    max_turns: int = 50
    player_action_weights: dict[Action, float] = field(
        default_factory=lambda: {
            Action.SHOOT: 0.5,
            Action.SLAM: 0.3,
            Action.DODGE: 0.2,
        }
    )
    enemy_action_weights: dict[Action, float] = field(
        default_factory=lambda: {
            Action.SHOOT: 0.4,
            Action.SLAM: 0.4,
            Action.DODGE: 0.2,
        }
    )
    damage_multiplier: float = 1.0
    dodge_reduction: float = 0.5  # damage reduction when dodging


@dataclass
class SimulationResult:
    """Aggregated results from a Monte Carlo run."""

    iterations: int
    wins: int = 0
    losses: int = 0
    ttk_values: list[float] = field(default_factory=list)
    winning_actions: list[Action] = field(default_factory=list)
    losing_actions: list[Action] = field(default_factory=list)

    @property
    def win_rate(self) -> float:
        """Fraction of wins."""
        if self.iterations == 0:
            return 0.0
        return self.wins / self.iterations

    @property
    def avg_ttk(self) -> float:
        """Average turns to kill (only wins)."""
        if not self.ttk_values:
            return 0.0
        return sum(self.ttk_values) / len(self.ttk_values)


class CombatSimulator:
    """Runs Monte Carlo combat simulations."""

    def __init__(
        self,
        player_factory: Callable[[], PlayerController],
        enemy_factory: Callable[[], Enemy],
        config: Optional[SimulationConfig] = None,
        seed: Optional[int] = None,
    ) -> None:
        """Initialize simulator.

        Args:
            player_factory: Callable returning a fresh PlayerController.
            enemy_factory: Callable returning a fresh Enemy.
            config: Simulation configuration. Defaults to SimulationConfig().
            seed: Random seed for reproducibility.
        """
        self.player_factory = player_factory
        self.enemy_factory = enemy_factory
        self.config = config or SimulationConfig()
        self.rng = random.Random(seed)

    def _choose_action(self, weights: dict[Action, float]) -> Action:
        """Pick an action based on weights."""
        actions = list(weights.keys())
        probs = [weights[a] for a in actions]
        return self.rng.choices(actions, weights=probs, k=1)[0]

    def _simulate_one(self) -> tuple[bool, int, Action]:
        """Simulate one encounter.

        Returns:
            (player_won, turns_used, final_action)
        """
        player = Combatant.from_player(self.player_factory())
        enemy = Combatant.from_enemy(self.enemy_factory())

        turns = 0
        final_action = Action.SHOOT  # default

        while turns < self.config.max_turns:
            turns += 1

            # Player turn
            player_action = self._choose_action(self.config.player_action_weights)
            if player_action == Action.SHOOT:
                damage = player.attack * self.config.damage_multiplier
                enemy.health -= max(0, damage - enemy.defense * 0.5)
            elif player_action == Action.SLAM:
                # Slam ignores some defense, but slower
                damage = player.attack * 1.5 * self.config.damage_multiplier
                enemy.health -= max(0, damage - enemy.defense * 0.2)
            elif player_action == Action.DODGE:
                # No damage, but reduces next incoming damage
                pass

            if enemy.health <= 0:
                return True, turns, player_action

            # Enemy turn
            enemy_action = self._choose_action(self.config.enemy_action_weights)
            if enemy_action == Action.SHOOT:
                damage = enemy.attack * self.config.damage_multiplier
                if player_action == Action.DODGE:
                    damage *= self.config.dodge_reduction
                player.health -= max(0, damage - player.defense * 0.5)
            elif enemy_action == Action.SLAM:
                damage = enemy.attack * 1.5 * self.config.damage_multiplier
                if player_action == Action.DODGE:
                    damage *= self.config.dodge_reduction
                player.health -= max(0, damage - player.defense * 0.2)
            elif enemy_action == Action.DODGE:
                pass

            if player.health <= 0:
                return False, turns, player_action

        # Timeout: player loses if enemy still alive
        return False, turns, player_action

    def run(self, iterations: int = 1000) -> SimulationResult:
        """Run the simulation.

        Args:
            iterations: Number of encounters to simulate.

        Returns:
            SimulationResult with aggregated data.
        """
        if iterations <= 0:
            raise ValueError("iterations must be positive")

        result = SimulationResult(iterations=iterations)

        for _ in range(iterations):
            won, turns, action = self._simulate_one()
            if won:
                result.wins += 1
                result.ttk_values.append(turns)
                result.winning_actions.append(action)
            else:
                result.losses += 1
                result.losing_actions.append(action)

        return result