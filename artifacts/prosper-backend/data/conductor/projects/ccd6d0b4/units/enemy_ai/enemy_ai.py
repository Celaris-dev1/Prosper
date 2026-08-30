"""
Enemy AI manager: spawns, updates, and recycles enemies using a pool.
"""
from __future__ import annotations

import random
from typing import List, Optional, Tuple

from enemy import Enemy, Vector2
from pathfinding import Pathfinding
from difficulty import Difficulty


class EnemyPool:
    """
    Object pool for Enemy instances to reduce allocation overhead.
    """

    def __init__(self, initial_size: int = 10) -> None:
        self._pool: List[Enemy] = []
        self._active: List[Enemy] = []
        self._next_id = 0
        for _ in range(initial_size):
            self._pool.append(self._create_dummy())

    def _create_dummy(self) -> Enemy:
        """Create a dummy enemy for pooling (will be reinitialized on spawn)."""
        # Use default difficulty and pathfinding; will be overwritten on spawn.
        return Enemy(
            enemy_id=-1,
            position=Vector2(),
            difficulty=Difficulty(),
            pathfinding=Pathfinding(),
        )

    def spawn(
        self,
        position: Vector2,
        difficulty: Difficulty,
        pathfinding: Pathfinding,
        aggro_radius: float = 300.0,
        attack_range: float = 150.0,
        attack_cooldown: float = 1.0,
        damage: float = 10.0,
    ) -> Enemy:
        """
        Get an enemy from the pool and initialize it.

        Args:
            position: Spawn position.
            difficulty: Difficulty scaling object.
            pathfinding: Pathfinding instance.
            aggro_radius: Aggro radius.
            attack_range: Attack range.
            attack_cooldown: Time between attacks.
            damage: Base damage.

        Returns:
            Initialized Enemy instance.
        """
        if self._pool:
            enemy = self._pool.pop()
        else:
            enemy = self._create_dummy()
        enemy.id = self._next_id
        self._next_id += 1
        enemy.position = position
        enemy.velocity = Vector2()
        enemy.difficulty = difficulty
        enemy.pathfinding = pathfinding
        enemy.aggro_radius = aggro_radius
        enemy.attack_range = attack_range
        enemy.attack_cooldown = attack_cooldown
        enemy.damage = damage
        enemy.max_health = difficulty.scale_health(100.0)
        enemy.health = enemy.max_health
        enemy.speed = difficulty.scale_speed(100.0)
        enemy.state = "patrol"
        enemy.patrol_target = enemy._random_patrol_target()
        enemy.attack_timer = 0.0
        enemy.path = []
        enemy.path_index = 0
        self._active.append(enemy)
        return enemy

    def despawn(self, enemy: Enemy) -> None:
        """Return enemy to pool if it's active."""
        if enemy in self._active:
            self._active.remove(enemy)
            self._pool.append(enemy)

    def update_all(
        self,
        dt: float,
        player_pos: Vector2,
        obstacles: List[Tuple[float, float, float]],
    ) -> None:
        """Update all active enemies."""
        for enemy in self._active:
            enemy.update(dt, player_pos, obstacles)
            if not enemy.is_alive:
                self.despawn(enemy)

    def clear(self) -> None:
        """Despawn all active enemies."""
        for enemy in list(self._active):
            self.despawn(enemy)

    @property
    def active_count(self) -> int:
        return len(self._active)


class EnemyAI:
    """
    High-level manager for enemy spawning and updates.

    Attributes:
        pool: EnemyPool instance.
        difficulty: Current difficulty.
        pathfinding: Pathfinding instance.
        spawn_interval: Base time between spawns.
        spawn_timer: Timer for next spawn.
        max_enemies: Maximum active enemies.
    """

    def __init__(
        self,
        difficulty: Difficulty,
        pathfinding: Pathfinding,
        spawn_interval: float = 2.0,
        max_enemies: int = 20,
        initial_pool_size: int = 10,
    ) -> None:
        self.difficulty = difficulty
        self.pathfinding = pathfinding
        self.spawn_interval = spawn_interval
        self.max_enemies = max_enemies
        self.pool = EnemyPool(initial_pool_size)
        self.spawn_timer = 0.0

    def update(
        self,
        dt: float,
        player_pos: Vector2,
        obstacles: List[Tuple[float, float, float]],
    ) -> None:
        """
        Update all enemies and handle spawning.

        Args:
            dt: Delta time.
            player_pos: Player position.
            obstacles: List of (x, y, radius) obstacles.
        """
        # Update existing enemies
        self.pool.update_all(dt, player_pos, obstacles)

        # Spawn new enemies if below max and timer elapsed
        if self.pool.active_count < self.max_enemies:
            self.spawn_timer += dt
            scaled_interval = self.difficulty.scale_spawn_rate(self.spawn_interval)
            if self.spawn_timer >= scaled_interval:
                self.spawn_timer = 0.0
                self._spawn_enemy(player_pos)

    def _spawn_enemy(self, player_pos: Vector2) -> None:
        """Spawn an enemy at a random position away from player."""
        # Generate spawn position at a distance from player
        angle = random.uniform(0, 2 * 3.14159)
        distance = random.uniform(400, 600)
        spawn_pos = Vector2(
            player_pos.x + distance * math.cos(angle),
            player_pos.y + distance * math.sin(angle),
        )
        self.pool.spawn(
            position=spawn_pos,
            difficulty=self.difficulty,
            pathfinding=self.pathfinding,
        )

    def set_difficulty(self, difficulty: Difficulty) -> None:
        """Update difficulty for future spawns."""
        self.difficulty = difficulty