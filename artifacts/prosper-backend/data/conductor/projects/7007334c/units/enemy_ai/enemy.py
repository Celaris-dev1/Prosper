from __future__ import annotations
from typing import Tuple, Optional, Callable
import math
import random
import logging

logger = logging.getLogger(__name__)

class BaseEnemy:
    """
    Base class for platformer enemies.
    Implements a simple state machine: PATROL, CHASE, ATTACK, DEAD.
    Handles movement, aggro detection, and attack cooldowns.
    """

    # State constants
    PATROL = "PATROL"
    CHASE = "CHASE"
    ATTACK = "ATTACK"
    DEAD = "DEAD"

    def __init__(
        self,
        x: float,
        y: float,
        patrol_range: Tuple[float, float] = (0, 10),
        speed: float = 1.0,
        aggro_radius: float = 5.0,
        attack_range: float = 1.0,
        attack_cooldown: float = 1.0,
        max_health: float = 100.0,
    ) -> None:
        """
        Initialize enemy.

        Args:
            x: Initial x position.
            y: Initial y position.
            patrol_range: (min_x, max_x) for patrol movement.
            speed: Movement speed (units per second).
            aggro_radius: Distance at which enemy becomes aggressive.
            attack_range: Distance at which enemy can attack.
            attack_cooldown: Seconds between attacks.
            max_health: Maximum health.
        """
        self.x = x
        self.y = y
        self.patrol_min, self.patrol_max = patrol_range
        self.speed = speed
        self.aggro_radius = aggro_radius
        self.attack_range = attack_range
        self.attack_cooldown = attack_cooldown
        self.max_health = max_health
        self.health = max_health

        self.state = self.PATROL
        self.direction = 1  # 1 = right, -1 = left
        self._attack_timer = 0.0
        self._patrol_target = self.x + self.direction * (self.patrol_max - self.patrol_min) / 2

    @property
    def is_alive(self) -> bool:
        return self.state != self.DEAD

    def take_damage(self, amount: float) -> None:
        """Reduce health, transition to DEAD if health <= 0."""
        if not self.is_alive:
            return
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.state = self.DEAD
            logger.info(f"Enemy at ({self.x}, {self.y}) died.")

    def update(self, dt: float, player_pos: Optional[Tuple[float, float]] = None) -> None:
        """
        Update enemy logic.

        Args:
            dt: Delta time in seconds.
            player_pos: Current player position (x, y) if visible, else None.
        """
        if not self.is_alive:
            return

        # Update attack cooldown
        self._attack_timer = max(0.0, self._attack_timer - dt)

        # State transitions based on player proximity
        if player_pos is not None:
            dist = math.hypot(player_pos[0] - self.x, player_pos[1] - self.y)
            if dist <= self.aggro_radius:
                if dist <= self.attack_range and self._attack_timer == 0.0:
                    self.state = self.ATTACK
                else:
                    self.state = self.CHASE
            else:
                self.state = self.PATROL

        # Execute current state behavior
        if self.state == self.PATROL:
            self._patrol(dt)
        elif self.state == self.CHASE:
            self._chase(dt, player_pos)
        elif self.state == self.ATTACK:
            self._attack(player_pos)

    def _patrol(self, dt: float) -> None:
        """Move back and forth within patrol range."""
        self.x += self.direction * self.speed * dt
        # Reverse direction at boundaries
        if self.x <= self.patrol_min:
            self.x = self.patrol_min
            self.direction = 1
        elif self.x >= self.patrol_max:
            self.x = self.patrol_max
            self.direction = -1

    def _chase(self, dt: float, player_pos: Optional[Tuple[float, float]]) -> None:
        """Move toward player horizontally."""
        if player_pos is None:
            return
        dx = player_pos[0] - self.x
        if abs(dx) > 0.1:
            self.direction = 1 if dx > 0 else -1
            self.x += self.direction * self.speed * dt

    def _attack(self, player_pos: Optional[Tuple[float, float]]) -> None:
        """
        Execute attack. Override in subclass.
        """
        if self._attack_timer == 0.0:
            self._attack_timer = self.attack_cooldown
            # Placeholder attack action
            logger.info(f"Enemy attacks at ({self.x}, {self.y})")
        # After attack, return to chase or patrol
        self.state = self.CHASE

    def set_patrol_range(self, min_x: float, max_x: float) -> None:
        """Update patrol boundaries."""
        if min_x > max_x:
            raise ValueError("min_x must be <= max_x")
        self.patrol_min = min_x
        self.patrol_max = max_x

    def reset(self, x: float, y: float) -> None:
        """Reset enemy to initial state for pooling."""
        self.x = x
        self.y = y
        self.health = self.max_health
        self.state = self.PATROL
        self.direction = 1
        self._attack_timer = 0.0
        self._patrol_target = self.x + self.direction * (self.patrol_max - self.patrol_min) / 2

    def __repr__(self) -> str:
        return f"<BaseEnemy state={self.state} pos=({self.x:.2f}, {self.y:.2f})>"


# Example usage (commented out)
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    enemy = BaseEnemy(x=0, y=0, patrol_range=(-5, 5), speed=2.0)
    dt = 0.016
    for _ in range(100):
        enemy.update(dt, player_pos=(10, 0))
        print(enemy)
    enemy.take_damage(100)
    print(enemy)