"""
Enemy entity with state machine (patrol, aggro, attack) and AI behaviors.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from pathfinding import Pathfinding
from difficulty import Difficulty


@dataclass
class Vector2:
    """Simple 2D vector."""
    x: float = 0.0
    y: float = 0.0

    def __add__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> "Vector2":
        return Vector2(self.x * scalar, self.y * scalar)

    def __truediv__(self, scalar: float) -> "Vector2":
        return Vector2(self.x / scalar, self.y / scalar)

    def length(self) -> float:
        return math.hypot(self.x, self.y)

    def normalize(self) -> "Vector2":
        length = self.length()
        if length == 0:
            return Vector2()
        return Vector2(self.x / length, self.y / length)

    def distance_to(self, other: "Vector2") -> float:
        return (self - other).length()


class EnemyState:
    PATROL = "patrol"
    AGGRO = "aggro"
    ATTACK = "attack"


class Enemy:
    """
    Represents a single enemy ship.

    Attributes:
        id: Unique identifier.
        position: Current position.
        velocity: Current velocity.
        health: Current health.
        max_health: Maximum health.
        state: Current AI state.
        patrol_target: Waypoint for patrol state.
        aggro_radius: Distance at which enemy becomes aggressive.
        attack_range: Distance at which enemy can attack.
        attack_cooldown: Time between attacks.
        damage: Damage dealt per attack.
        speed: Movement speed.
        pathfinding: Pathfinding instance for obstacle avoidance.
        difficulty: Difficulty scaling object.
    """

    def __init__(
        self,
        enemy_id: int,
        position: Vector2,
        difficulty: Difficulty,
        pathfinding: Pathfinding,
        aggro_radius: float = 300.0,
        attack_range: float = 150.0,
        attack_cooldown: float = 1.0,
        damage: float = 10.0,
    ) -> None:
        self.id = enemy_id
        self.position = position
        self.velocity = Vector2()
        self.difficulty = difficulty
        self.pathfinding = pathfinding
        self.aggro_radius = aggro_radius
        self.attack_range = attack_range
        self.attack_cooldown = attack_cooldown
        self.damage = damage

        # Apply difficulty scaling
        self.max_health = difficulty.scale_health(100.0)
        self.health = self.max_health
        self.speed = difficulty.scale_speed(100.0)

        self.state = EnemyState.PATROL
        self.patrol_target = self._random_patrol_target()
        self.attack_timer = 0.0
        self.path: List[Vector2] = []
        self.path_index = 0

    def _random_patrol_target(self) -> Vector2:
        """Generate a random patrol waypoint within a reasonable area."""
        return Vector2(
            self.position.x + random.uniform(-200, 200),
            self.position.y + random.uniform(-200, 200),
        )

    def take_damage(self, amount: float) -> None:
        """Reduce health by amount, clamped to zero."""
        self.health = max(0.0, self.health - amount)

    @property
    def is_alive(self) -> bool:
        return self.health > 0

    def set_state(self, new_state: str) -> None:
        """Change state and reset state-specific timers."""
        if new_state == self.state:
            return
        self.state = new_state
        if new_state == EnemyState.PATROL:
            self.patrol_target = self._random_patrol_target()
            self.path = []
        elif new_state == EnemyState.ATTACK:
            self.attack_timer = 0.0

    def update(self, dt: float, player_pos: Vector2, obstacles: List[Tuple[float, float, float]]) -> None:
        """
        Update enemy based on current state.

        Args:
            dt: Delta time in seconds.
            player_pos: Player's current position.
            obstacles: List of (x, y, radius) for collision avoidance.
        """
        if not self.is_alive:
            return

        # Determine state based on distance to player
        dist_to_player = self.position.distance_to(player_pos)
        if dist_to_player <= self.aggro_radius:
            if dist_to_player <= self.attack_range:
                self.set_state(EnemyState.ATTACK)
            else:
                self.set_state(EnemyState.AGGRO)
        else:
            self.set_state(EnemyState.PATROL)

        # Update based on state
        if self.state == EnemyState.PATROL:
            self._patrol(dt, obstacles)
        elif self.state == EnemyState.AGGRO:
            self._chase(dt, player_pos, obstacles)
        elif self.state == EnemyState.ATTACK:
            self._attack(dt, player_pos, obstacles)

    def _patrol(self, dt: float, obstacles: List[Tuple[float, float, float]]) -> None:
        """Move toward patrol target, avoiding obstacles."""
        if self.position.distance_to(self.patrol_target) < 10.0:
            self.patrol_target = self._random_patrol_target()
            self.path = []

        # Use pathfinding if obstacles exist, else direct movement
        if obstacles:
            if not self.path or self.path_index >= len(self.path):
                self._compute_path(self.patrol_target, obstacles)
            if self.path:
                next_waypoint = self.path[self.path_index]
                direction = (next_waypoint - self.position).normalize()
                self.velocity = direction * self.speed
                if self.position.distance_to(next_waypoint) < 5.0:
                    self.path_index += 1
        else:
            direction = (self.patrol_target - self.position).normalize()
            self.velocity = direction * self.speed

        self.position += self.velocity * dt

    def _chase(self, dt: float, player_pos: Vector2, obstacles: List[Tuple[float, float, float]]) -> None:
        """Move toward player, avoiding obstacles."""
        if obstacles:
            if not self.path or self.path_index >= len(self.path):
                self._compute_path(player_pos, obstacles)
            if self.path:
                next_waypoint = self.path[self.path_index]
                direction = (next_waypoint - self.position).normalize()
                self.velocity = direction * self.speed
                if self.position.distance_to(next_waypoint) < 5.0:
                    self.path_index += 1
        else:
            direction = (player_pos - self.position).normalize()
            self.velocity = direction * self.speed

        self.position += self.velocity * dt

    def _attack(self, dt: float, player_pos: Vector2, obstacles: List[Tuple[float, float, float]]) -> None:
        """Stay in range and fire at player on cooldown."""
        # Keep moving toward player if out of range (shouldn't happen, but safe)
        if self.position.distance_to(player_pos) > self.attack_range * 1.2:
            self._chase(dt, player_pos, obstacles)
        else:
            self.velocity = Vector2()
            self.attack_timer += dt
            if self.attack_timer >= self.attack_cooldown:
                self.attack_timer = 0.0
                # In a real game, this would trigger a projectile via combat_system.
                # Here we just log or set a flag.
                # For now, we do nothing; the combat system will handle it.
                pass

    def _compute_path(self, target: Vector2, obstacles: List[Tuple[float, float, float]]) -> None:
        """Compute a path to target using pathfinding."""
        # Convert world coordinates to grid coordinates (simplified)
        # We'll use a simple grid resolution of 10 units per cell.
        grid_resolution = 10.0
        start = (int(self.position.x // grid_resolution), int(self.position.y // grid_resolution))
        goal = (int(target.x // grid_resolution), int(target.y // grid_resolution))
        # Build obstacle grid (simplified: mark cells that intersect obstacles)
        obstacle_cells = set()
        for ox, oy, radius in obstacles:
            # Mark cells within radius
            min_x = int((ox - radius) // grid_resolution)
            max_x = int((ox + radius) // grid_resolution)
            min_y = int((oy - radius) // grid_resolution)
            max_y = int((oy + radius) // grid_resolution)
            for x in range(min_x, max_x + 1):
                for y in range(min_y, max_y + 1):
                    obstacle_cells.add((x, y))

        path_cells = self.pathfinding.find_path(start, goal, obstacle_cells)
        if path_cells:
            self.path = [Vector2(x * grid_resolution, y * grid_resolution) for x, y in path_cells]
            self.path_index = 0
        else:
            # Fallback: direct path
            self.path = [target]
            self.path_index = 0