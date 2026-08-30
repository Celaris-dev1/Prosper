import json
import os
import random
from typing import List, Optional

from .models import (
    Direction,
    Point,
    Snake,
    GameState,
    LevelConfig,
    PowerUp,
    PowerUpType,
    Obstacle,
)


class GameEngine:
    def __init__(self, width: int = 20, height: int = 20, initial_level: int = 1):
        self.width = width
        self.height = height
        self.state = GameState(level=initial_level)
        self._init_level(initial_level)

    def _init_level(self, level: int) -> None:
        speed = 1.0 + (level - 1) * 0.2
        config = LevelConfig(width=self.width, height=self.height, speed=speed)
        if level > 1:
            for _ in range(level - 1):
                x = random.randint(2, self.width - 3)
                y = random.randint(2, self.height - 3)
                config.obstacles.append(Point(x, y))
        self.state.config = config
        self.state.obstacles = [Obstacle(p) for p in config.obstacles]
        start_x = self.width // 2
        start_y = self.height // 2
        self.state.snake = Snake(
            body=[Point(start_x, start_y), Point(start_x - 1, start_y), Point(start_x - 2, start_y)]
        )
        self.state.snake.direction = Direction.RIGHT
        self.state.food = []
        self._spawn_food()
        self.state.power_ups = []
        self.state.tick_count = 0
        self.state.game_over = False
        self.state.won = False

    def _spawn_food(self) -> None:
        occupied = self._occupied_cells()
        free = [
            Point(x, y)
            for x in range(self.width)
            for y in range(self.height)
            if Point(x, y) not in occupied
        ]
        if free:
            for _ in range(self.state.config.food_count):
                if not free:
                    break
                pos = random.choice(free)
                self.state.food.append(pos)
                free.remove(pos)

    def _occupied_cells(self) -> set:
        cells = set(self.state.snake.body)
        cells.update(o.position for o in self.state.obstacles)
        cells.update(p.position for p in self.state.power_ups)
        cells.update(self.state.food)
        return cells

    def change_direction(self, new_direction: Direction) -> None:
        current = self.state.snake.direction
        if (
            (current == Direction.UP and new_direction == Direction.DOWN)
            or (current == Direction.DOWN and new_direction == Direction.UP)
            or (current == Direction.LEFT and new_direction == Direction.RIGHT)
            or (current == Direction.RIGHT and new_direction == Direction.LEFT)
        ):
            return
        self.state.snake.direction = new_direction

    def tick(self) -> None:
        if self.state.game_over or self.state.won:
            return
        self.state.tick_count += 1
        snake = self.state.snake
        head = snake.head
        if head is None:
            self.state.game_over = True
            return
        new_head = head + Point(*snake.direction.value)

        # Wall collision
        if not (0 <= new_head.x < self.width and 0 <= new_head.y < self.height):
            self.state.game_over = True
            return

        # Obstacle collision
        if any(o.position == new_head for o in self.state.obstacles):
            self.state.game_over = True
            return

        # Food detection
        will_grow = new_head in self.state.food

        # Power-up detection
        power_up = next((p for p in self.state.power_ups if p.position == new_head), None)
        if power_up:
            self._apply_power_up(power_up)
            self.state.power_ups.remove(power_up)

        # Move snake
        snake.move(snake.direction, grow=will_grow)

        # Self collision (head hits body after move)
        if snake.head in snake.body[1:]:
            self.state.game_over = True
            return

        # Food eaten
        if will_grow:
            self.state.score += 10
            self.state.food.remove(new_head)
            self._spawn_food()

        # Power-up spawn
        if self.state.tick_count % self.state.config.power_up_spawn_interval == 0:
            self._spawn_power_up()

        # Shield countdown
        if snake.shield_active:
            snake.shield_ticks -= 1
            if snake.shield_ticks <= 0:
                snake.shield_active = False

        # Win condition: snake fills all free cells
        if len(snake.body) >= self.width * self.height - len(self.state.obstacles):
            self.state.won = True

    def _spawn_power_up(self) -> None:
        occupied = self._occupied_cells()
        free = [
            Point(x, y)
            for x in range(self.width)
            for y in range(self.height)
            if Point(x, y) not in occupied
        ]
        if free:
            pos = random.choice(free)
            ptype = random.choice(list(PowerUpType))
            duration = 20 if ptype == PowerUpType.SHIELD else 0
            self.state.power_ups.append(PowerUp(position=pos, type=ptype, duration=duration))

    def _apply_power_up(self, power_up: PowerUp) -> None:
        if power_up.type == PowerUpType.SLOW_GROWTH:
            self.state.snake.growth_pending += 1
            self.state.score += 5
        elif power_up.type == PowerUpType.SHIELD:
            self.state.snake.shield_active = True
            self.state.snake.shield_ticks = power_up.duration
            self.state.score += 5

    def get_state(self) -> dict:
        return {
            "level": self.state.level,
            "score": self.state.score,
            "snake": [{"x": p.x, "y": p.y} for p in self.state.snake.body],
            "direction": self.state.snake.direction.name,
            "food": [{"x": p.x, "y": p.y} for p in self.state.food],
            "power_ups": [
                {"x": p.position.x, "y": p.position.y, "type": p.type.value}
                for p in self.state.power_ups
            ],
            "obstacles": [{"x": o.position.x, "y": o.position.y} for o in self.state.obstacles],
            "game_over": self.state.game_over,
            "won": self.state.won,
            "tick_count": self.state.tick_count,
            "shield_active": self.state.snake.shield_active,
            "shield_ticks": self.state.snake.shield_ticks,
        }


class LeaderboardService:
    def __init__(self, storage_path: str = "leaderboard.json"):
        self.storage_path = storage_path
        self._scores = self._load()

    def _load(self) -> List[dict]:
        if os.path.exists(self.storage_path):
            with open(self.storage_path, "r") as f:
                return json.load(f)
        return []

    def _save(self) -> None:
        with open(self.storage_path, "w") as f:
            json.dump(self._scores, f, indent=2)

    def add_score(self, name: str, score: int) -> None:
        self._scores.append({"name": name, "score": score})
        self._scores.sort(key=lambda x: x["score"], reverse=True)
        self._scores = self._scores[:10]
        self._save()

    def get_top_scores(self, limit: int = 10) -> List[dict]:
        return self._scores[:limit]