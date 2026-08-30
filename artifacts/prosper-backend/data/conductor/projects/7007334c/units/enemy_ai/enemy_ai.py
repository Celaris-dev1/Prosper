"""
Enemy AI module for Neon Platformer.
Handles patrol behavior, aggro detection, attack patterns, object pooling, and boss multi-phase logic.
Designed to integrate with player_controller and level_system modules.
"""

import math
import random
import time
from enum import Enum, auto
from typing import List, Optional, Tuple, Callable, Any

class EnemyState(Enum):
    """Enemy finite state machine states."""
    PATROL = auto()
    CHASE = auto()
    ATTACK = auto()
    STUNNED = auto()
    DEAD = auto()

class EnemyType(Enum):
    """Enemy archetypes."""
    BASIC = auto()
    FLYING = auto()
    BOSS = auto()

class AttackPattern(Enum):
    """Attack patterns for enemies."""
    MELEE = auto()
    RANGED = auto()
    CHARGE = auto()
    SPREAD = auto()

class EnemyConfig:
    """Configuration for an enemy type."""
    def __init__(
        self,
        enemy_type: EnemyType,
        health: float,
        speed: float,
        aggro_radius: float,
        attack_range: float,
        attack_cooldown: float,
        damage: float,
        attack_pattern: AttackPattern,
        patrol_waypoints: Optional[List[Tuple[float, float]]] = None
    ):
        self.enemy_type = enemy_type
        self.health = health
        self.speed = speed
        self.aggro_radius = aggro_radius
        self.attack_range = attack_range
        self.attack_cooldown = attack_cooldown
        self.damage = damage
        self.attack_pattern = attack_pattern
        self.patrol_waypoints = patrol_waypoints if patrol_waypoints else [(0.0, 0.0)]

class Enemy:
    """Base enemy entity with state machine."""
    def __init__(self, config: EnemyConfig, spawn_pos: Tuple[float, float]):
        self.config = config
        self.position = list(spawn_pos)
        self.velocity = [0.0, 0.0]
        self.health = config.health
        self.state = EnemyState.PATROL
        self.attack_cooldown_timer = 0.0
        self.stun_timer = 0.0
        self.patrol_index = 0
        self.active = True
        self.attack_callback: Optional[Callable[[Enemy, Any], None]] = None
        self.damage_callback: Optional[Callable[[Enemy, float], None]] = None

    def update(self, dt: float, player_pos: Tuple[float, float], level_geometry: Any) -> None:
        """Update enemy state and behavior."""
        if not self.active:
            return

        # Timer updates
        if self.attack_cooldown_timer > 0:
            self.attack_cooldown_timer -= dt
        if self.stun_timer > 0:
            self.stun_timer -= dt
            if self.stun_timer <= 0:
                self.state = EnemyState.PATROL

        # State machine
        if self.state == EnemyState.PATROL:
            self._patrol(dt)
        elif self.state == EnemyState.CHASE:
            self._chase(dt, player_pos)
        elif self.state == EnemyState.ATTACK:
            self._attack(dt, player_pos)
        elif self.state == EnemyState.STUNNED:
            pass  # No movement while stunned
        elif self.state == EnemyState.DEAD:
            self.active = False

        # Check aggro
        if self.state in (EnemyState.PATROL, EnemyState.CHASE):
            dist = self._distance_to(player_pos)
            if dist <= self.config.aggro_radius:
                if self.state != EnemyState.CHASE:
                    self.state = EnemyState.CHASE
            else:
                if self.state == EnemyState.CHASE:
                    self.state = EnemyState.PATROL

        # Check attack range
        if self.state == EnemyState.CHASE:
            dist = self._distance_to(player_pos)
            if dist <= self.config.attack_range:
                if self.attack_cooldown_timer <= 0:
                    self.state = EnemyState.ATTACK
                    self.attack_cooldown_timer = self.config.attack_cooldown

    def _patrol(self, dt: float) -> None:
        """Move between waypoints."""
        if not self.config.patrol_waypoints:
            return
        target = self.config.patrol_waypoints[self.patrol_index]
        dx = target[0] - self.position[0]
        dy = target[1] - self.position[1]
        dist = math.hypot(dx, dy)
        if dist < 0.1:
            self.patrol_index = (self.patrol_index + 1) % len(self.config.patrol_waypoints)
            return
        step = self.config.speed * dt
        self.position[0] += (dx / dist) * step
        self.position[1] += (dy / dist) * step

    def _chase(self, dt: float, player_pos: Tuple[float, float]) -> None:
        """Move toward player."""
        dx = player_pos[0] - self.position[0]
        dy = player_pos[1] - self.position[1]
        dist = math.hypot(dx, dy)
        if dist == 0:
            return
        step = self.config.speed * dt
        self.position[0] += (dx / dist) * step
        self.position[1] += (dy / dist) * step

    def _attack(self, dt: float, player_pos: Tuple[float, float]) -> None:
        """Perform attack based on pattern."""
        if self.attack_callback:
            self.attack_callback(self, player_pos)
        self.state = EnemyState.CHASE  # Return to chase after attack

    def take_damage(self, amount: float) -> None:
        """Apply damage to enemy."""
        if not self.active:
            return
        self.health -= amount
        if self.damage_callback:
            self.damage_callback(self, amount)
        if self.health <= 0:
            self.state = EnemyState.DEAD
            self.active = False

    def stun(self, duration: float) -> None:
        """Stun enemy for a duration."""
        if self.state == EnemyState.DEAD:
            return
        self.state = EnemyState.STUNNED
        self.stun_timer = duration

    def _distance_to(self, other_pos: Tuple[float, float]) -> float:
        return math.hypot(self.position[0] - other_pos[0], self.position[1] - other_pos[1])

class BossEnemy(Enemy):
    """Boss enemy with multiple phases."""
    def __init__(self, config: EnemyConfig, spawn_pos: Tuple[float, float], phases: List[EnemyConfig]):
        super().__init__(config, spawn_pos)
        self.phases = phases
        self.current_phase = 0
        self.phase_health_ratios = self._compute_phase_health_ratios()

    def _compute_phase_health_ratios(self) -> List[float]:
        """Calculate health thresholds for each phase."""
        if not self.phases:
            return [0.0]
        total_health = self.config.health
        ratios = []
        for i, phase_config in enumerate(self.phases):
            # Phase health is a fraction of max health; for simplicity we use 1/len(phases)
            ratios.append((i + 1) / len(self.phases))
        return ratios

    def take_damage(self, amount: float) -> None:
        """Override to handle phase transitions."""
        super().take_damage(amount)
        if self.active and self.current_phase < len(self.phases) - 1:
            health_ratio = self.health / self.config.health
            if health_ratio <= self.phase_health_ratios[self.current_phase]:
                self.current_phase += 1
                self.config = self.phases[self.current_phase]  # Switch to next phase config
                # Reset some state
                self.attack_cooldown_timer = 0.0
                self.state = EnemyState.PATROL

class EnemyPool:
    """Object pool for enemy instances to reuse and reduce garbage collection."""
    def __init__(self, factory: Callable[[], Enemy], initial_size: int = 10):
        self.factory = factory
        self.pool: List[Enemy] = []
        self.active_enemies: List[Enemy] = []
        for _ in range(initial_size):
            enemy = factory()
            enemy.active = False
            self.pool.append(enemy)

    def spawn(self, spawn_pos: Tuple[float, float]) -> Optional[Enemy]:
        """Get an enemy from pool or create new if needed."""
        enemy = None
        if self.pool:
            enemy = self.pool.pop()
        else:
            enemy = self.factory()
        enemy.position = list(spawn_pos)
        enemy.health = enemy.config.health
        enemy.state = EnemyState.PATROL
        enemy.active = True
        self.active_enemies.append(enemy)
        return enemy

    def despawn(self, enemy: Enemy) -> None:
        """Return enemy to pool."""
        if enemy in self.active_enemies:
            self.active_enemies.remove(enemy)
        enemy.active = False
        self.pool.append(enemy)

    def update_all(self, dt: float, player_pos: Tuple[float, float], level_geometry: Any) -> None:
        """Update all active enemies."""
        for enemy in self.active_enemies[:]:  # Copy for safe removal
            enemy.update(dt, player_pos, level_geometry)
            if not enemy.active:
                self.despawn(enemy)

# Example usage (commented out):
# if __name__ == "__main__":
#     config = EnemyConfig(
#         enemy_type=EnemyType.BASIC,
#         health=50,
#         speed=2.0,
#         aggro_radius=5.0,
#         attack_range=1.0,
#         attack_cooldown=1.0,
#         damage=10,
#         attack_pattern=AttackPattern.MELEE,
#         patrol_waypoints=[(0,0), (5,0), (5,5)]
#     )
#     pool = EnemyPool(lambda: Enemy(config, (0,0)), initial_size=3)
#     enemy = pool.spawn((0,0))
#     pool.update_all(0.016, (10,10), None)