"""
Enemy entity with patrol, chase, attack behaviors and difficulty scaling.
"""
from __future__ import annotations
from typing import List, Optional, Dict, Any
from .pathfinding import Vector3, Grid, Pathfinder

# Dependencies from other units (assumed to exist)
from player_controller import Player
from combat_system import CombatSystem


class DifficultyManager:
    """
    Scales enemy stats based on a difficulty level (1-10).
    """
    BASE_STATS = {
        'health': 100,
        'speed': 5.0,
        'damage': 10,
        'aggro_radius': 15.0,
        'patrol_radius': 10.0,
        'attack_cooldown': 1.5,
    }

    @staticmethod
    def scale_stats(difficulty_level: int) -> Dict[str, float]:
        if not 1 <= difficulty_level <= 10:
            raise ValueError("Difficulty level must be between 1 and 10")
        factor = 1.0 + (difficulty_level - 1) * 0.15
        stats = DifficultyManager.BASE_STATS.copy()
        stats['health'] *= factor
        stats['damage'] *= factor
        stats['speed'] *= (1.0 + (difficulty_level - 1) * 0.05)
        stats['aggro_radius'] *= (1.0 + (difficulty_level - 1) * 0.1)
        stats['patrol_radius'] *= (1.0 + (difficulty_level - 1) * 0.05)
        stats['attack_cooldown'] = max(0.5, stats['attack_cooldown'] - (difficulty_level - 1) * 0.05)
        return stats


class Enemy:
    """
    Represents a single enemy unit.
    States: 'patrol', 'chase', 'attack', 'dead'
    """
    def __init__(
        self,
        enemy_id: int,
        enemy_type: str,
        position: Vector3,
        difficulty_level: int = 1,
        patrol_waypoints: Optional[List[Vector3]] = None,
    ):
        self.id = enemy_id
        self.type = enemy_type
        self.position = position
        self.difficulty_level = difficulty_level
        self.stats = DifficultyManager.scale_stats(difficulty_level)
        self.health = self.stats['health']
        self.max_health = self.health
        self.state = 'patrol'
        self.patrol_waypoints = patrol_waypoints if patrol_waypoints else [position]
        self.current_waypoint_index = 0
        self.path: List[Vector3] = []
        self.path_index = 0
        self.attack_timer = 0.0
        self.alive = True

    def update(self, dt: float, player: Player, grid: Grid, combat: CombatSystem) -> None:
        """Main update loop. dt in seconds."""
        if not self.alive:
            return

        # Validate inputs
        if dt <= 0:
            raise ValueError("dt must be positive")
        if not isinstance(player, Player):
            raise TypeError("player must be a Player instance")
        if not isinstance(grid, Grid):
            raise TypeError("grid must be a Grid instance")
        if not isinstance(combat, CombatSystem):
            raise TypeError("combat must be a CombatSystem instance")

        # Distance to player
        dist_to_player = self.position.distance_to(player.position)

        # State transitions
        if self.state == 'patrol':
            if dist_to_player <= self.stats['aggro_radius']:
                self.state = 'chase'
            else:
                self._patrol(dt, grid)
        elif self.state == 'chase':
            if dist_to_player > self.stats['aggro_radius'] * 1.5:
                self.state = 'patrol'
                self.path = []
            else:
                self._chase(dt, player, grid)
        elif self.state == 'attack':
            if dist_to_player > self.stats['aggro_radius']:
                self.state = 'chase'
            else:
                self._attack(dt, player, combat)

        # Update attack timer
        if self.attack_timer > 0:
            self.attack_timer = max(0.0, self.attack_timer - dt)

    def _patrol(self, dt: float, grid: Grid) -> None:
        """Move between patrol waypoints."""
        if not self.patrol_waypoints:
            return
        target = self.patrol_waypoints[self.current_waypoint_index]
        if self.position.distance_to(target) < 0.5:
            self.current_waypoint_index = (self.current_waypoint_index + 1) % len(self.patrol_waypoints)
            target = self.patrol_waypoints[self.current_waypoint_index]

        # Simple direct movement (no pathfinding for patrol)
        direction = (target - self.position).normalize()
        self.position = self.position + direction * self.stats['speed'] * dt

    def _chase(self, dt: float, player: Player, grid: Grid) -> None:
        """Move toward player using pathfinding."""
        # Recompute path if needed
        if not self.path or self.path_index >= len(self.path):
            pathfinder = Pathfinder(grid)
            new_path = pathfinder.find_path(self.position, player.position)
            if new_path is None:
                # No path, fallback to direct movement
                direction = (player.position - self.position).normalize()
                self.position = self.position + direction * self.stats['speed'] * dt
                return
            self.path = new_path
            self.path_index = 0

        # Move along path
        if self.path_index < len(self.path):
            target = self.path[self.path_index]
            direction = (target - self.position).normalize()
            self.position = self.position + direction * self.stats['speed'] * dt
            if self.position.distance_to(target) < 0.5:
                self.path_index += 1

        # If close enough to player, switch to attack
        if self.position.distance_to(player.position) <= 2.0:
            self.state = 'attack'

    def _attack(self, dt: float, player: Player, combat: CombatSystem) -> None:
        """Attack the player with cooldown."""
        if self.attack_timer <= 0:
            combat.deal_damage(player, self.stats['damage'])
            self.attack_timer = self.stats['attack_cooldown']

    def take_damage(self, amount: float) -> None:
        """Apply damage to enemy."""
        if not self.alive:
            return
        if amount < 0:
            raise ValueError("Damage cannot be negative")
        self.health -= amount
        if self.health <= 0:
            self.die()

    def die(self) -> None:
        """Mark enemy as dead."""
        self.alive = False
        self.state = 'dead'

    def apply_difficulty(self, level: int) -> None:
        """Rescale stats and restore health proportionally."""
        if not 1 <= level <= 10:
            raise ValueError("Difficulty level must be between 1 and 10")
        old_max = self.max_health
        self.stats = DifficultyManager.scale_stats(level)
        self.max_health = self.stats['health']
        if old_max > 0:
            self.health = self.health * (self.max_health / old_max)
        else:
            self.health = self.max_health
        self.difficulty_level = level