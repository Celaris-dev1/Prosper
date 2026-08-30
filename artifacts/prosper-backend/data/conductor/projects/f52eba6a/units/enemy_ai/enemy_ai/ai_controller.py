from typing import List, Optional, Any, Protocol
from .enemy import Enemy, EnemyState, EnemyType
from .enemy_pool import EnemyPool
from .pathfinding import Pathfinding
from .patrol import PatrolBehavior
from .aggro import AggroDetection
from .attack_patterns import AttackPatternManager
from .difficulty import DifficultyManager

class PlayerControllerProtocol(Protocol):
    def get_position(self) -> tuple: ...
    def is_alive(self) -> bool: ...

class CombatSystemProtocol(Protocol):
    def apply_damage(self, target: Any, damage: int) -> None: ...
    def can_attack(self, attacker: Any, target: Any) -> bool: ...

class AIController:
    def __init__(self, player: PlayerControllerProtocol, combat: CombatSystemProtocol,
                 grid: List[List[bool]], difficulty_manager: DifficultyManager,
                 enemy_pool: EnemyPool, pathfinding: Pathfinding):
        self.player = player
        self.combat = combat
        self.grid = grid
        self.difficulty_manager = difficulty_manager
        self.enemy_pool = enemy_pool
        self.pathfinding = pathfinding
        self.patrol_behavior = PatrolBehavior(self)
        self.aggro_detection = AggroDetection(self)
        self.attack_pattern_manager = AttackPatternManager(self)

    def update(self, dt: float) -> None:
        # Update difficulty scaling
        self.difficulty_manager.update(dt)
        # Update all active enemies
        for enemy in self.enemy_pool.get_active_enemies():
            self._update_enemy(enemy, dt)

    def _update_enemy(self, enemy: Enemy, dt: float) -> None:
        enemy.update(dt)
        if enemy.state == EnemyState.DEAD:
            return
        # Check aggro
        if self.aggro_detection.should_aggro(enemy):
            enemy.state = EnemyState.CHASE
        # Handle states
        if enemy.state == EnemyState.PATROL:
            self.patrol_behavior.update(enemy, dt)
        elif enemy.state == EnemyState.CHASE:
            self._chase(enemy, dt)
        elif enemy.state == EnemyState.ATTACK:
            self.attack_pattern_manager.execute(enemy, dt)

    def _chase(self, enemy: Enemy, dt: float) -> None:
        # Move towards player using pathfinding
        player_pos = self.player.get_position()
        start = (int(enemy.position[0]), int(enemy.position[1]))
        end = (int(player_pos[0]), int(player_pos[1]))
        path = self.pathfinding.find_path(start, end)
        if path and len(path) > 1:
            next_node = path[1]
            # Move enemy towards next_node
            dx = next_node[0] - enemy.position[0]
            dy = next_node[1] - enemy.position[1]
            dist = (dx**2 + dy**2) ** 0.5
            if dist > 0:
                move_x = dx / dist * enemy.speed * dt
                move_y = dy / dist * enemy.speed * dt
                enemy.position = (enemy.position[0] + move_x, enemy.position[1] + move_y, enemy.position[2])
        # Check if in attack range
        if self.combat.can_attack(enemy, self.player):
            enemy.state = EnemyState.ATTACK
            enemy.attack_cooldown = 0.0

    def spawn_enemy(self, enemy_type: EnemyType, position: tuple) -> Enemy:
        return self.enemy_pool.spawn(enemy_type, position)

    def despawn_enemy(self, enemy: Enemy) -> None:
        self.enemy_pool.despawn(enemy)