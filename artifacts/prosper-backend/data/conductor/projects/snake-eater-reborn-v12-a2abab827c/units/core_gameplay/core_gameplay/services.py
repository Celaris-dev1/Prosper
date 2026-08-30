"""Core game logic for Snake Eater Reborn."""
from __future__ import annotations

import random
import uuid
from typing import Dict, Optional

from .models import Direction, Food, GameState, GameStatus, Position, Snake


class GameService:
    """Manages game instances and their logic."""

    def __init__(self) -> None:
        self._games: Dict[str, GameState] = {}

    def create_game(self, width: int = 20, height: int = 20) -> GameState:
        """Create a new game with a snake in the center and random food."""
        if width < 5 or height < 5:
            raise ValueError("Board dimensions must be at least 5x5")

        game_id = uuid.uuid4().hex
        # Snake starts at center, length 3, moving right
        center_x = width // 2
        center_y = height // 2
        body = [
            Position(center_x, center_y),
            Position(center_x - 1, center_y),
            Position(center_x - 2, center_y),
        ]
        snake = Snake(body=body, direction=Direction.RIGHT)

        # Place food at a random empty cell
        food_pos = self._random_free_position(width, height, snake.body)
        food = Food(position=food_pos)

        state = GameState(
            game_id=game_id,
            width=width,
            height=height,
            snake=snake,
            food=food,
        )
        self._games[game_id] = state
        return state

    def get_game(self, game_id: str) -> Optional[GameState]:
        """Retrieve a game by ID."""
        return self._games.get(game_id)

    def delete_game(self, game_id: str) -> bool:
        """Remove a game from memory."""
        return self._games.pop(game_id, None) is not None

    def move(self, game_id: str, direction: Direction) -> GameState:
        """Apply a move to the game and return the updated state."""
        state = self._games.get(game_id)
        if not state:
            raise KeyError(f"Game {game_id} not found")
        if state.status != GameStatus.ACTIVE:
            raise ValueError("Game is not active")

        # Prevent reversing into itself
        if self._is_opposite(state.snake.direction, direction):
            direction = state.snake.direction

        # Compute new head
        head = state.snake.head
        dx, dy = self._direction_delta(direction)
        new_head = Position(head.x + dx, head.y + dy)

        # Check wall collision
        if self._hits_wall(new_head, state.width, state.height):
            state.status = GameStatus.LOST
            state.moves += 1
            return state

        # Check self collision (excluding tail if not growing)
        will_eat = new_head == state.food.position
        body_to_check = state.snake.body
        if not will_eat and len(body_to_check) > 1:
            # Tail will move, so exclude it from collision
            body_to_check = body_to_check[:-1]
        if new_head in body_to_check:
            state.status = GameStatus.LOST
            state.moves += 1
            return state

        # Apply movement
        if will_eat:
            state.snake.grow(new_head)
            state.score += 10
            # Place new food
            state.food.position = self._random_free_position(
                state.width, state.height, state.snake.body
            )
            # Check win condition: snake fills the board
            if len(state.snake.body) == state.width * state.height:
                state.status = GameStatus.WON
        else:
            state.snake.move(new_head)

        state.snake.direction = direction
        state.moves += 1
        return state

    def _random_free_position(
        self, width: int, height: int, occupied: list[Position]
    ) -> Position:
        """Return a random position not in occupied."""
        free_cells = [
            Position(x, y)
            for x in range(width)
            for y in range(height)
            if Position(x, y) not in occupied
        ]
        if not free_cells:
            raise ValueError("No free cells left")
        return random.choice(free_cells)

    @staticmethod
    def _direction_delta(direction: Direction) -> tuple[int, int]:
        """Return (dx, dy) for a direction."""
        if direction == Direction.UP:
            return 0, -1
        if direction == Direction.DOWN:
            return 0, 1
        if direction == Direction.LEFT:
            return -1, 0
        if direction == Direction.RIGHT:
            return 1, 0
        raise ValueError(f"Unknown direction: {direction}")

    @staticmethod
    def _is_opposite(d1: Direction, d2: Direction) -> bool:
        """Check if two directions are opposite."""
        opposites = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return opposites.get(d1) == d2

    @staticmethod
    def _hits_wall(pos: Position, width: int, height: int) -> bool:
        """Check if a position is outside the board."""
        return pos.x < 0 or pos.x >= width or pos.y < 0 or pos.y >= height