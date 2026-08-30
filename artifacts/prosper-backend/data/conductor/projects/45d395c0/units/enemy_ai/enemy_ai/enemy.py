"""
Enemy AI core implementation.
Handles state machine, movement, combat interactions.
"""

from __future__ import annotations
from typing import Optional, Callable, Tuple, Dict, Any
import math
import logging
from enum import Enum, auto

# Dependencies from other units (assumed to exist)
# These would be imported from the project's actual modules.
# For now we define minimal stubs to keep this file self-contained.
class PlayerController:
    """Placeholder for player controller dependency."""
    def get_position(self) -> Tuple[float, float]:
        return (0.0, 0.0)

    def get_health(self) -> float:
        return 100.0

class CombatSystem:
    """Placeholder for combat system dependency."""
    def apply_damage(self, target_id: str, amount: float) -> bool:
        return True

    def can_attack(self, attacker_id: str, target_id: str) -> bool:
        return True

logger = logging.getLogger(__name__)

class EnemyState(Enum):
    """Enemy AI states."""
    IDLE = auto()
    PATROL = auto()
    CHASE = auto()
    ATTACK = auto()
    HIT = auto()
    DEAD = auto()

class Enemy:
    """
    Represents a single enemy instance.
    Uses a finite state machine for behavior.
    """

    def __init__(
        self,
        enemy_id: str,
        position: Tuple[float, float],
        stats: Dict[str, float],
        player_controller: PlayerController,
        combat_system: CombatSystem,
        pathfinder: "Pathfinder" = None,
        on_death: Optional[Callable[[str], None]] = None,
    ):
        self.id = enemy_id
        self.position = list(position)
        self.stats = stats.copy()
        self.player_controller = player_controller
        self.combat_system = combat_system
        self.pathfinder = pathfinder
        self.on_death = on_death

        # State machine
        self.state = EnemyState.PATROL
        self.state_timer = 0.0
        self.patrol_target: Optional[Tuple[float, float]] = None
        self.path: list = []
        self.path_index = 0

        # Combat
        self.health = self.stats.get("max_health", 100.0)
        self.attack_cooldown = 0.0
        self.attack_range = self.stats.get("attack_range", 2.0)
        self.aggro_radius = self.stats.get("aggro_radius", 10.0)
        self.move_speed = self.stats.get("move_speed", 3.0)

        # Flags
        self.is_active = True

        # Set initial patrol target
        self._set_random_patrol_target()

    def _set_random_patrol_target(self) -> None:
        """Choose a random patrol point near current position."""
        import random
        x = self.position[0] + random.uniform(-5, 5)
        y = self.position[1] + random.uniform(-5, 5)
        self.patrol_target = (x, y)

    def update(self, dt: float) -> None:
        """Main update loop called every frame."""
        if not self.is_active or self.state == EnemyState.DEAD:
            return

        self.state_timer += dt
        self.attack_cooldown = max(0.0, self.attack_cooldown - dt)

        # Check for death
        if self.health <= 0:
            self._die()
            return

        # Get player position
        player_pos = self.player_controller.get_position()
        distance_to_player = self._distance(player_pos)

        # State transitions based on distance
        if self.state in (EnemyState.PATROL, EnemyState.IDLE):
            if distance_to_player <= self.aggro_radius:
                self.state = EnemyState.CHASE
                logger.debug(f"Enemy {self.id} aggroed")
        elif self.state == EnemyState.CHASE:
            if distance_to_player <= self.attack_range:
                self.state = EnemyState.ATTACK
                logger.debug(f"Enemy {self.id} attacking")
            elif distance_to_player > self.aggro_radius * 1.5:
                self.state = EnemyState.PATROL
                self._set_random_patrol_target()

        # Execute current state
        if self.state == EnemyState.PATROL:
            self._patrol(dt)
        elif self.state == EnemyState.CHASE:
            self._chase(player_pos, dt)
        elif self.state == EnemyState.ATTACK:
            self._attack(player_pos, dt)

    def _patrol(self, dt: float) -> None:
        """Move toward patrol target."""
        if self.patrol_target is None:
            self._set_random_patrol_target()
            return

        dx = self.patrol_target[0] - self.position[0]
        dy = self.patrol_target[1] - self.position[1]
        dist = math.hypot(dx, dy)

        if dist < 0.5:
            # Reached patrol point, pick new
            self._set_random_patrol_target()
            return

        # Move toward target
        step = self.move_speed * dt
        if dist > step:
            self.position[0] += (dx / dist) * step
            self.position[1] += (dy / dist) * step
        else:
            self.position = list(self.patrol_target)

    def _chase(self, player_pos: Tuple[float, float], dt: float) -> None:
        """Move toward player, optionally using pathfinding."""
        if self.pathfinder:
            # Use pathfinding to get next waypoint
            path = self.pathfinder.find_path(
                (self.position[0], self.position[1]),
                player_pos
            )
            if path and len(path) > 1:
                next_point = path[1]  # Skip current node
                self._move_towards(next_point, dt)
                return

        # Direct movement
        self._move_towards(player_pos, dt)

    def _move_towards(self, target: Tuple[float, float], dt: float) -> None:
        """Move towards a target point."""
        dx = target[0] - self.position[0]
        dy = target[1] - self.position[1]
        dist = math.hypot(dx, dy)
        if dist < 0.01:
            return
        step = self.move_speed * dt
        self.position[0] += (dx / dist) * step
        self.position[1] += (dy / dist) * step

    def _attack(self, player_pos: Tuple[float, float], dt: float) -> None:
        """Attack the player if in range and cooldown ready."""
        if self.attack_cooldown > 0.0:
            return

        distance = self._distance(player_pos)
        if distance <= self.attack_range:
            # Perform attack
            damage = self.stats.get("damage", 10.0)
            success = self.combat_system.apply_damage(
                target_id="player",
                amount=damage
            )
            if success:
                self.attack_cooldown = self.stats.get("attack_cooldown", 1.0)
                logger.debug(f"Enemy {self.id} attacked for {damage}")
            else:
                # Attack failed, maybe out of range or invalid
                self.state = EnemyState.CHASE
        else:
            # Player moved out of range
            self.state = EnemyState.CHASE

    def take_damage(self, amount: float) -> None:
        """Apply damage to enemy."""
        if self.state == EnemyState.DEAD:
            return
        self.health -= amount
        if self.health <= 0:
            self._die()
        else:
            self.state = EnemyState.HIT
            self.state_timer = 0.0

    def _die(self) -> None:
        """Handle enemy death."""
        self.state = EnemyState.DEAD
        self.is_active = False
        if self.on_death:
            self.on_death(self.id)
        logger.info(f"Enemy {self.id} died")

    def _distance(self, other: Tuple[float, float]) -> float:
        return math.hypot(self.position[0] - other[0], self.position[1] - other[1])

    def reset(self, position: Tuple[float, float], stats: Dict[str, float]) -> None:
        """Reset enemy for reuse from pool."""
        self.position = list(position)
        self.stats = stats.copy()
        self.health = stats.get("max_health", 100.0)
        self.attack_cooldown = 0.0
        self.state = EnemyState.PATROL
        self.state_timer = 0.0
        self.is_active = True
        self._set_random_patrol_target()
        logger.debug(f"Enemy {self.id} reset")