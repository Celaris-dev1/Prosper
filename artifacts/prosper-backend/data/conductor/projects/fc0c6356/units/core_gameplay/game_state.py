from typing import List, Tuple, Optional
from .towers import Tower, TowerType
from .enemies import Enemy, EnemyType

# Constants
GRID_WIDTH = 20
GRID_HEIGHT = 15
START_LIVES = 20
START_MONEY = 200
MAX_WAVES = 20

class GameState:
    def __init__(self):
        self.grid = [[None for _ in range(GRID_WIDTH)] for _ in range(GRID_HEIGHT)]
        self.towers: List[Tower] = []
        self.enemies: List[Enemy] = []
        self.wave_number = 0
        self.lives = START_LIVES
        self.money = START_MONEY
        self.score = 0
        self.game_over = False
        self.won = False

    def place_tower(self, tower_type: TowerType, position: Tuple[int, int]) -> bool:
        x, y = position
        if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
            return False
        if self.grid[y][x] is not None:
            return False
        # Check cost
        cost = self._get_tower_cost(tower_type)
        if self.money < cost:
            return False
        tower = Tower(tower_type, position)
        self.towers.append(tower)
        self.grid[y][x] = tower
        self.money -= cost
        return True

    def upgrade_tower(self, position: Tuple[int, int]) -> bool:
        x, y = position
        if not (0 <= x < GRID_WIDTH and 0 <= y < GRID_HEIGHT):
            return False
        tower = self.grid[y][x]
        if tower is None:
            return False
        # Upgrade cost: 50% of base cost
        cost = int(tower.stats["cost"] * 0.5)
        if self.money < cost:
            return False
        if not tower.upgrade():
            return False
        self.money -= cost
        return True

    def _get_tower_cost(self, tower_type: TowerType) -> int:
        # Base costs from Tower stats
        return {
            TowerType.BASIC: 50,
            TowerType.SNIPER: 100,
            TowerType.CANNON: 75,
            TowerType.FROST: 60,
        }[tower_type]

    def add_score(self, points: int) -> None:
        self.score += points

    def lose_life(self, amount: int = 1) -> None:
        self.lives -= amount
        if self.lives <= 0:
            self.lives = 0
            self.game_over = True

    def update(self, dt: float) -> None:
        if self.game_over or self.won:
            return
        # Update enemies
        for enemy in self.enemies:
            enemy.move(dt)
            if enemy.reached_end():
                self.lose_life(1)
                enemy.alive = False
        # Remove dead enemies and add score
        self.enemies = [e for e in self.enemies if e.is_alive()]
        # Towers shoot
        for tower in self.towers:
            if tower.can_shoot(dt):
                target = self._find_target(tower)
                if target:
                    damage = tower.shoot(target)
                    target.take_damage(damage)
                    if not target.is_alive():
                        self.add_score(target.reward)
                        self.money += target.reward
        # Check win/lose
        if self.wave_number >= MAX_WAVES and not self.enemies:
            self.won = True
            self.game_over = True

    def _find_target(self, tower: Tower) -> Optional[Enemy]:
        # Find first enemy in range
        for enemy in self.enemies:
            if self._in_range(tower, enemy):
                return enemy
        return None

    def _in_range(self, tower: Tower, enemy: Enemy) -> bool:
        dx = tower.position[0] - enemy.position[0]
        dy = tower.position[1] - enemy.position[1]
        return (dx**2 + dy**2) ** 0.5 <= tower.stats["range"]