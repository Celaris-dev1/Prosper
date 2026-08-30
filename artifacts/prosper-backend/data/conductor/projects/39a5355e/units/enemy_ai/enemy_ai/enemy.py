"""
Base enemy class with patrol, aggro, and attack behaviors.
Uses a simple state machine. All coordinates are in world units (pixels).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Optional, Tuple, Callable
import math

class EnemyState(Enum):
    PATROL = auto()
    CHASE = auto()
    ATTACK = auto()
    DEAD = auto()

@dataclass
class Enemy:
    """
    A generic enemy with configurable patrol range, aggro radius, and attack.
    """
    x: float
    y: float
    patrol_left: float
    patrol_right: float
    speed: float = 50.0
    aggro_radius: float = 100.0
    attack_range: float = 30.0
    attack_cooldown: float = 1.0
    damage: int = 10
    max_health: int = 20

    # Internal state
    state: EnemyState = EnemyState.PATROL
    direction: int = 1  # 1 = right, -1 = left
    health: int = field(init=False)
    cooldown_timer: float = 0.0
    _patrol_center: float = field(init=False)

    def __post_init__(self):
        self.health = self.max_health
        self._patrol_center = (self.patrol_left + self.patrol_right) / 2
        # Validate patrol bounds
        if self.patrol_right <= self.patrol_left:
            raise ValueError("patrol_right must be greater than patrol_left")

    def update(self, dt: float, player_pos: Optional[Tuple[float, float]]) -> None:
        """
        Update enemy logic. dt is time delta in seconds.
        player_pos is the player's (x, y) or None if not in scene.
        """
        if self.state == EnemyState.DEAD:
            return

        # Cooldown timer
        if self.cooldown_timer > 0:
            self.cooldown_timer = max(0.0, self.cooldown_timer - dt)

        # Determine if player is within aggro radius
        player_in_aggro = False
        if player_pos is not None:
            dx = player_pos[0] - self.x
            dy = player_pos[1] - self.y
            dist = math.hypot(dx, dy)
            player_in_aggro = dist <= self.aggro_radius

        # State transitions
        if self.state == EnemyState.PATROL:
            if player_in_aggro:
                self.state = EnemyState.CHASE
            else:
                self._patrol(dt)
        elif self.state == EnemyState.CHASE:
            if not player_in_aggro:
                self.state = EnemyState.PATROL
                # Face toward patrol center
                self.direction = 1 if self._patrol_center >= self.x else -1
            else:
                # If close enough, attack
                if player_pos is not None:
                    dist = math.hypot(player_pos[0] - self.x, player_pos[1] - self.y)
                    if dist <= self.attack_range and self.cooldown_timer == 0:
                        self.state = EnemyState.ATTACK
                    else:
                        self._move_toward(player_pos[0], dt)
        elif self.state == EnemyState.ATTACK:
            # Perform attack once, then return to chase
            self._attack(player_pos)
            self.cooldown_timer = self.attack_cooldown
            self.state = EnemyState.CHASE

    def take_damage(self, amount: int) -> None:
        """Reduce health by amount. Dies if health <= 0."""
        if self.state == EnemyState.DEAD:
            return
        self.health -= amount
        if self.health <= 0:
            self.health = 0
            self.die()

    def die(self) -> None:
        """Mark enemy as dead."""
        self.state = EnemyState.DEAD
        # Could trigger death animation, drop loot, etc.

    def _patrol(self, dt: float) -> None:
        """Move back and forth between patrol bounds."""
        self.x += self.direction * self.speed * dt
        if self.x <= self.patrol_left:
            self.x = self.patrol_left
            self.direction = 1
        elif self.x >= self.patrol_right:
            self.x = self.patrol_right
            self.direction = -1

    def _move_toward(self, target_x: float, dt: float) -> None:
        """Move horizontally toward a target x coordinate."""
        if target_x > self.x:
            self.direction = 1
        else:
            self.direction = -1
        self.x += self.direction * self.speed * dt

    def _attack(self, player_pos: Optional[Tuple[float, float]]) -> None:
        """
        Perform an attack. In a real game this would spawn a hitbox, play animation,
        and apply damage to the player if in range.
        """
        # Placeholder for actual attack logic
        if player_pos is not None:
            # Check if player is still in range (attack_range * 1.5 to allow slight lag)
            dist = math.hypot(player_pos[0] - self.x, player_pos[1] - self.y)
            if dist <= self.attack_range * 1.5:
                # Notify any listeners (e.g., player damage system)
                self.on_attack(damage=self.damage)

    def on_attack(self, damage: int) -> None:
        """Callback hook for when attack lands. Override in subclasses."""
        # In a real game, this would call player.take_damage(damage)
        pass