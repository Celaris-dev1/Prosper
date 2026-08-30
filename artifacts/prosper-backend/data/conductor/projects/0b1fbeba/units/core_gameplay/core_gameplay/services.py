import random
from typing import Dict, Optional

from .models import Direction, GameStatus, Position, GameState

DIRECTION_VECTORS = {
    Direction.UP: Position(0, -1),
    Direction.DOWN: Position(0, 1),
    Direction.LEFT: Position(-1, 0),
    Direction.RIGHT: Position(1, 0),
}

OPPOSITE_DIRECTIONS = {
    Direction.UP: Direction.DOWN,
    Direction.DOWN: Direction.UP,
    Direction.LEFT: Direction.RIGHT,
    Direction.RIGHT: Direction.LEFT,
}


class SnakeGame:
    def __init__(self, width: int = 20, height: int = 20, initial_length: int = 3):
        if width < 5 or height < 5:
            raise ValueError("Grid too small")
        if initial_length < 1 or initial_length > width * height:
            raise ValueError("Invalid initial length")
        self.width = width
        self.height = height
        self.state = GameState(width=width, height=height)
        start_x = width // 2
        start_y = height // 2
        self.state.snake = [Position(start_x - i, start_y) for i in range(initial_length)]
        self.state.direction = Direction.RIGHT
        self._place_food()

    def _place_food(self):
        occupied = set(self.state.snake)
        free_cells = [
            Position(x, y)
            for x in range(self.width)
            for y in range(self.height)
            if Position(x, y) not in occupied
        ]
        if not free_cells:
            self.state.status = GameStatus.WON
            self.state.food = None
            return
        self.state.food = random.choice(free_cells)

    def change_direction(self, new_direction: Direction):
        if new_direction != OPPOSITE_DIRECTIONS[self.state.direction]:
            self.state.direction = new_direction

    def tick(self):
        if self.state.status != GameStatus.PLAYING:
            return
        head = self.state.snake[0]
        new_head = head + DIRECTION_VECTORS[self.state.direction]
        if not (0 <= new_head.x < self.width and 0 <= new_head.y < self.height):
            self.state.status = GameStatus.GAME_OVER
            return
        will_eat = (new_head == self.state.food)
        self.state.snake.insert(0, new_head)
        if will_eat:
            self.state.score += 10
        else:
            self.state.snake.pop()
        if new_head in self.state.snake[1:]:
            self.state.status = GameStatus.GAME_OVER
            return
        if will_eat:
            self._place_food()
        self.state.tick_count += 1

    def to_dict(self):
        return {
            "width": self.state.width,
            "height": self.state.height,
            "snake": [{"x": p.x, "y": p.y} for p in self.state.snake],
            "direction": self.state.direction.value,
            "food": {"x": self.state.food.x, "y": self.state.food.y} if self.state.food else None,
            "score": self.state.score,
            "status": self.state.status.value,
            "tick_count": self.state.tick_count,
        }


class GameManager:
    def __init__(self):
        self._games: Dict[str, SnakeGame] = {}

    def create_game(self, game_id: str, width: int = 20, height: int = 20, initial_length: int = 3) -> SnakeGame:
        if game_id in self._games:
            raise ValueError(f"Game {game_id} already exists")
        game = SnakeGame(width, height, initial_length)
        self._games[game_id] = game
        return game

    def get_game(self, game_id: str) -> Optional[SnakeGame]:
        return self._games.get(game_id)

    def delete_game(self, game_id: str):
        self._games.pop(game_id, None)

    def list_games(self):
        return list(self._games.keys())