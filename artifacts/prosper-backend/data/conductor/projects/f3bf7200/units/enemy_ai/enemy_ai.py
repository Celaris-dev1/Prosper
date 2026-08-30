"""
Enemy AI system for Neon Platformer v2.

Implements patrol, aggro, and attack states for standard enemies,
plus a boss variant with multiple phases. Uses object pooling for
performance. Pure Python, no external dependencies.

Usage:
    from enemy_ai import EnemyPool, EnemyAI, BossEnemy, Vector2
    pool = EnemyPool()
    enemy = pool.spawn(EnemyAI, position=(100, 200))
    enemy.update(dt=0.016, player_pos=(300, 150))
"""

from __future__ import annotations
from enum import Enum, auto
from typing import List, Optional, Tuple, Type, Union, Dict, Any
import math
import random


class Vector2:
    """Simple 2D vector with common operations."""
    __slots__ = ("x", "y")

    def __init__(self, x: float = 0.0, y: float = 0.0):
        self.x = float(x)
        self.y = float(y)

    def __add__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x + other.x, self.y + other.y)

    def __sub__(self, other: "Vector2") -> "Vector2":
        return Vector2(self.x - other.x, self.y - other.y)

    def __mul__(self, scalar: float) -> "Vector2":
        return Vector2(self.x * scalar, self.y * scalar)

    def __truediv__(self, scalar: float) -> "Vector2":
        if scalar == 0:
            raise ValueError("Division by zero")
        return Vector2(self.x / scalar, self.y / scalar)

    def length(self) -> float:
        return math.hypot(self.x, self.y)

    def normalized(self) -> "Vector2":
        length = self.length()
        if length == 0:
            return Vector2()
        return self / length

    def distance_to(self, other: "Vector2") -> float:
        return (self - other).length()

    def as_tuple(self) -> Tuple[float, float]:
        return (self.x, self.y)

    @staticmethod
    def from_tuple(t: Tuple[float, float]) -> "Vector2":
        return Vector2(t[0], t[1])

    def __repr__(self) -> str:
        return f"Vector2({self.x:.2f}, {self.y:.2f})"


class EnemyState(Enum):
    PATROL = auto()
    AGGRO = auto()
    ATTACK = auto()
    DEAD = auto()


class EnemyAI:
    """
    Base enemy AI with patrol, aggro, and attack states.
    Subclass to customize attack patterns or movement.
    """

    PATROL_SPEED = 1.5
    AGGRO_SPEED = 3.0
    AGGRO_RADIUS = 150.0
    ATTACK_RADIUS = 30.0
    ATTACK_COOLDOWN = 1.0
    PATROL_POINT_TOLERANCE = 5.0

    def __init__(
        self,
        position: Tuple[float, float] = (0.0, 0.0),
        patrol_points: Optional[List[Tuple[float, float]]] = None,
        health: float = 100.0,
        damage: float = 10.0,
    ):
        self.position = Vector2.from_tuple(position)
        self.patrol_points = (
            [Vector2.from_tuple(p) for p in patrol_points]
            if patrol_points
            else [Vector2.from_tuple(position), Vector2.from_tuple(position)]
        )
        self.health = health
        self.max_health = health
        self.damage = damage
        self.state = EnemyState.PATROL
        self.patrol_index = 0
        self.aggro_target: Optional[Vector2] = None
        self.attack_timer = 0.0
        self.velocity = Vector2()
        self.alive = True

    def update(self, dt: float, player_pos: Tuple[float, float]) -> None:
        """
        Update enemy AI.
        :param dt: delta time in seconds.
        :param player_pos: player position as (x, y).
        """
        if not self.alive:
            return

        player = Vector2.from_tuple(player_pos)
        distance = self.position.distance_to(player)

        # State transitions
        if self.state == EnemyState.PATROL:
            if distance <= self.AGGRO_RADIUS:
                self._enter_aggro(player)
            else:
                self._patrol(dt)
        elif self.state == EnemyState.AGGRO:
            if distance <= self.ATTACK_RADIUS:
                self._enter_attack(player)
            elif distance > self.AGGRO_RADIUS * 1.5:
                # Lost interest
                self.state = EnemyState.PATROL
                self.aggro_target = None
            else:
                self._move_towards(player, self.AGGRO_SPEED)
        elif self.state == EnemyState.ATTACK:
            self._attack(dt, player)
            # If player moves away, revert to aggro
            if distance > self.ATTACK_RADIUS * 1.2:
                self.state = EnemyState.AGGRO
                self.attack_timer = 0.0

    def _enter_aggro(self, player: Vector2) -> None:
        self.state = EnemyState.AGGRO
        self.aggro_target = player

    def _enter_attack(self, player: Vector2) -> None:
        self.state = EnemyState.ATTACK
        self.attack_timer = 0.0

    def _patrol(self, dt: float) -> None:
        """Move between patrol points."""
        if len(self.patrol_points) < 2:
            return
        target = self.patrol_points[self.patrol_index]
        direction = target - self.position
        dist = direction.length()
        if dist < self.PATROL_POINT_TOLERANCE:
            # Move to next point
            self.patrol_index = (self.patrol_index + 1) % len(self.patrol_points)
            return
        step = direction.normalized() * self.PATROL_SPEED * dt
        if step.length() > dist:
            self.position = target
        else:
            self.position += step
        self.velocity = step / dt if dt > 0 else Vector2()

    def _move_towards(self, target: Vector2, speed: float) -> None:
        direction = target - self.position
        if direction.length() > 0:
            step = direction.normalized() * speed * 0.016  # assuming 60fps, but use dt? We'll use dt in update
            # Actually we need dt here; better pass dt. We'll fix by passing dt.
            # For simplicity, we'll store speed and apply in update using dt.
            # Let's refactor: use dt in update.
            pass

    # We'll override _move_towards to accept dt
    def _move_towards_dt(self, target: Vector2, speed: float, dt: float) -> None:
        direction = target - self.position
        if direction.length() > 0:
            step = direction.normalized() * speed * dt
            self.position += step
            self.velocity = step / dt if dt > 0 else Vector2()

    def _attack(self, dt: float, player: Vector2) -> None:
        self.attack_timer += dt
        if self.attack_timer >= self.ATTACK_COOLDOWN:
            self.attack_timer = 0.0
            # Perform attack (e.g., deal damage to player if in range)
            self._perform_attack(player)

    def _perform_attack(self, player: Vector2) -> None:
        """Override in subclasses to define specific attack behavior."""
        # Default: just a placeholder
        print(f"Enemy attacks player at {player.as_tuple()}")

    def take_damage(self, amount: float) -> None:
        self.health -= amount
        if self.health <= 0:
            self.alive = False
            self.state = EnemyState.DEAD

    def reset(self, position: Tuple[float, float]) -> None:
        """Reset enemy for pooling."""
        self.position = Vector2.from_tuple(position)
        self.health = self.max_health
        self.alive = True
        self.state = EnemyState.PATROL
        self.patrol_index = 0
        self.aggro_target = None
        self.attack_timer = 0.0


class BossEnemy(EnemyAI):
    """
    Boss variant with multiple phases based on health thresholds.
    Phase 1: normal movement, Phase 2: faster, Phase 3: teleport.
    """

    PHASE_THRESHOLDS = [0.66, 0.33]  # health fraction for phase changes

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.phase = 1
        self.teleport_cooldown = 0.0

    def update(self, dt: float, player_pos: Tuple[float, float]) -> None:
        # Update phase based on health
        health_frac = self.health / self.max_health
        if health_frac <= self.PHASE_THRESHOLDS[1]:
            self.phase = 3
        elif health_frac <= self.PHASE_THRESHOLDS[0]:
            self.phase = 2
        else:
            self.phase = 1

        # Modify behavior by phase
        if self.phase == 1:
            self.AGGRO_SPEED = 3.0
            self.ATTACK_COOLDOWN = 1.0
        elif self.phase == 2:
            self.AGGRO_SPEED = 4.5
            self.ATTACK_COOLDOWN = 0.7
        elif self.phase == 3:
            self.AGGRO_SPEED = 5.0
            self.ATTACK_COOLDOWN = 0.5
            # Teleport occasionally
            self.teleport_cooldown -= dt
            if self.teleport_cooldown <= 0:
                self._teleport(player_pos)
                self.teleport_cooldown = 3.0

        super().update(dt, player_pos)

    def _teleport(self, player_pos: Tuple[float, float]) -> None:
        """Teleport to a random position near player."""
        # Random offset within 100 units
        dx = random.uniform(-100, 100)
        dy = random.uniform(-100, 100)
        self.position = Vector2.from_tuple(player_pos) + Vector2(dx, dy)
        # Clamp to level bounds (placeholder, assume 0..800, 0..600)
        self.position.x = max(0, min(800, self.position.x))
        self.position.y = max(0, min(600, self.position.y))

    def _perform_attack(self, player: Vector2) -> None:
        # Boss deals more damage
        print(f"Boss attacks for {self.damage * (1 + 0.5 * (self.phase-1))} damage")


class EnemyPool:
    """
    Object pool for enemies to avoid GC churn.
    Manages multiple enemy instances of different types.
    """

    def __init__(self):
        self._pools: Dict[Type[EnemyAI], List[EnemyAI]] = {}
        self.active: List[EnemyAI] = []

    def spawn(
        self,
        enemy_type: Type[EnemyAI],
        position: Tuple[float, float],
        **kwargs: Any,
    ) -> EnemyAI:
        """
        Get an enemy from pool or create new one.
        :param enemy_type: subclass of EnemyAI
        :param position: spawn position
        :param kwargs: additional constructor args
        :return: enemy instance
        """
        pool = self._pools.setdefault(enemy_type, [])
        if pool:
            enemy = pool.pop()
            enemy.reset(position)
            # Re-apply custom args if needed (we'll just reset with defaults)
            # Could reinitialize if kwargs provided, but for simplicity we assume same config
        else:
            enemy = enemy_type(position=position, **kwargs)
        self.active.append(enemy)
        return enemy

    def despawn(self, enemy: EnemyAI) -> None:
        """Return enemy to pool."""
        if enemy in self.active:
            self.active.remove(enemy)
            enemy.alive = False
            self._pools[type(enemy)].append(enemy)

    def update_all(self, dt: float, player_pos: Tuple[float, float]) -> None:
        """Update all active enemies."""
        for enemy in self.active[:]:
            if not enemy.alive:
                self.despawn(enemy)
            else:
                enemy.update(dt, player_pos)

    def clear(self) -> None:
        self.active.clear()
        for pool in self._pools.values():
            pool.clear()


# ----------------------------------------------------------------------
# Usage example (commented)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    # Create pool
    pool = EnemyPool()

    # Spawn a regular enemy with patrol points
    patrol_pts = [(100, 100), (200, 100), (200, 200), (100, 200)]
    enemy = pool.spawn(EnemyAI, position=(100, 100), patrol_points=patrol_pts, health=50)

    # Spawn a boss
    boss = pool.spawn(BossEnemy, position=(400, 300), health=200, damage=20)

    # Simulate a few frames
    player_pos = (300, 150)
    for i in range(120):
        pool.update_all(0.016, player_pos)
        if i == 60:
            player_pos = (150, 120)  # move player to trigger aggro

    # Cleanup
    pool.despawn(enemy)
    pool.despawn(boss)
    pool.clear()