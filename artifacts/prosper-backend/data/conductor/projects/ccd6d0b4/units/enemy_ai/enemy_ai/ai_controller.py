"""
AI controller for enemy behaviors: patrol, aggro, attack, and pathfinding.
"""

from __future__ import annotations

import math
from typing import List, Optional, Tuple

from .enemy import Enemy, EnemyState
from .enemy_pool import EnemyPool
from .difficulty import DifficultyManager


class AIController:
    """
    Manages AI for all enemies in the game.

    Attributes:
        enemy_pool: Pool of enemies.
        difficulty: Difficulty manager.
        player_controller: Reference to player controller (dependency).
        combat_system: Reference to combat system (dependency).
    """

    def __init__(
        self,
        enemy_pool: EnemyPool,
        difficulty: DifficultyManager,
        player_controller,
        combat_system,
    ) -> None:
        """
        Initialize controller.

        Args:
            enemy_pool: EnemyPool instance.
            difficulty: DifficultyManager instance.
            player_controller: Player controller object (must have get_position()).
            combat_system: Combat system object (must have fire_enemy_attack()).
        """
        self.enemy_pool = enemy_pool
        self.difficulty = difficulty
        self.player_controller = player_controller
        self.combat_system = combat_system

    def update(self, dt: float) -> None:
        """
        Update all active enemies.

        Args:
            dt: Delta time.
        """
        player_pos = self.player_controller.get_position()
        for enemy in self.enemy_pool.get_active_enemies():
            self._update_enemy(enemy, player_pos, dt)

    def _update_enemy(self, enemy: Enemy, player_pos: Tuple[float, float], dt: float) -> None:
        """
        Update a single enemy based on its state.

        Args:
            enemy: Enemy to update.
            player_pos: Player position.
            dt: Delta time.
        """
        if enemy.state == EnemyState.DEAD:
            return

        # Check aggro transition.
        if enemy.state == EnemyState.PATROL:
            if enemy.in_aggro_range(player_pos):
                enemy.state = EnemyState.AGGRO
            else:
                self._patrol(enemy, dt)
        elif enemy.state == EnemyState.AGGRO:
            if enemy.in_attack_range(player_pos):
                enemy.state = EnemyState.ATTACK
            else:
                self._chase(enemy, player_pos, dt)
        elif enemy.state == EnemyState.ATTACK:
            if not enemy.in_attack_range(player_pos):
                enemy.state = EnemyState.AGGRO
            else:
                self._attack(enemy, player_pos, dt)

    def _patrol(self, enemy: Enemy, dt: float) -> None:
        """
        Simple patrol: move in a sine wave pattern.

        Args:
            enemy: Enemy to move.
            dt: Delta time.
        """
        # Use time-based sine wave for patrol direction.
        # For simplicity, we just move in a fixed direction and bounce.
        # In a real game, this would use waypoints.
        x, y = enemy.position
        vx, vy = enemy.velocity
        # If velocity is zero, set a default patrol direction.
        if vx == 0 and vy == 0:
            vx = enemy.speed
            vy = 0.0
        # Move.
        enemy.velocity = (vx, vy)
        enemy.update(dt)

    def _chase(self, enemy: Enemy, player_pos: Tuple[float, float], dt: float) -> None:
        """
        Move toward player.

        Args:
            enemy: Enemy to move.
            player_pos: Player position.
            dt: Delta time.
        """
        dx = player_pos[0] - enemy.position[0]
        dy = player_pos[1] - enemy.position[1]
        dist = math.hypot(dx, dy)
        if dist == 0:
            return
        # Normalize direction and scale by speed.
        vx = (dx / dist) * enemy.speed
        vy = (dy / dist) * enemy.speed
        enemy.velocity = (vx, vy)
        enemy.update(dt)

    def _attack(self, enemy: Enemy, player_pos: Tuple[float, float], dt: float) -> None:
        """
        Perform attack using combat system.

        Args:
            enemy: Enemy attacking.
            player_pos: Player position (unused but kept for interface).
            dt: Delta time.
        """
        # Call combat system to fire enemy attack.
        self.combat_system.fire_enemy_attack(enemy)

    def spawn_enemy(
        self,
        position: Tuple[float, float],
        base_stats: Optional[dict] = None,
        enemy_type: str = "fighter",
    ) -> Enemy:
        """
        Spawn an enemy with difficulty-scaled stats.

        Args:
            position: Spawn position.
            base_stats: Base stats dict (health, damage, speed, etc.).
            enemy_type: Type of enemy.

        Returns:
            Spawned Enemy.
        """
        if base_stats is None:
            base_stats = {
                "health": 100.0,
                "damage": 10.0,
                "speed": 50.0,
                "aggro_radius": 200.0,
                "attack_range": 50.0,
            }
        scaled = self.difficulty.get_scaled_stats(base_stats)
        return self.enemy_pool.spawn(
            position=position,
            health=scaled.get("health", 100.0),
            aggro_radius=scaled.get("aggro_radius", 200.0),
            attack_range=scaled.get("attack_range", 50.0),
            damage=scaled.get("damage", 10.0),
            speed=scaled.get("speed", 50.0),
            enemy_type=enemy_type,
        )