"""Core game logic service."""

from __future__ import annotations

import random
import uuid
from typing import Dict, Optional

from .models import (
    Direction,
    Food,
    GameConfig,
    GameState,
    Point,
    Snake,
)


class GameService:
    """Manages game instances and their lifecycle."""

    def __init__(self) -> None:
        self._games: Dict[str, GameState] = {}

    def new_game(
        self,
        width: int = 20,
        height: int = 20,
        initial_snake_length: int = 3,
        win_score: Optional[int] = None,
    ) -> GameState:
        """Create a new game and return its initial state."""
        config = GameConfig(
            width=width,
            height=height,
            initial_snake_length=initial_snake_length,
            win_score=win_score,
        )
        game_id = str(uuid.uuid4())

        # Place snake in the middle, moving right
        start_x = width // 2
        start_y = height // 2
        body = [
            Point(start_x - i, start_y) for i in range(initial_snake_length)
        ]
        snake = Snake(body=body, direction=Direction.RIGHT)

        food = self._spawn_food(snake, config)
        state = GameState(
            game_id=game_id,
            config=config,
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
        if game_id in self._games:
            del self._games[game_id]
            return True
        return False

    def move(self, game_id: str, direction: Direction) -> Optional[GameState]:
        """Apply a move to the game and return the updated state."""
        state = self._games.get(game_id)
        if state is None or state.game_over:
            return state

        # Prevent reversing into itself
        if self._is_reverse(state.snake.direction, direction):
            return state

        state.snake.direction = direction
        state.snake.move()

        # Check wall collision
        head = state.snake.head
        if (
            head.x < 0
            or head.x >= state.config.width
            or head.y < 0
            or head.y >= state.config.height
        ):
            state.game_over = True
            return state

        # Check self collision
        if self._hits_self(state.snake):
            state.game_over = True
            return state

        # Check food consumption
        if head == state.food.position:
            state.snake.grow_pending += 1
            state.score += 10
            state.food = self._spawn_food(state.snake, state.config)

            # Win condition
            if state.config.win_score is not None:
                if state.score >= state.config.win_score:
                    state.won = True
                    state.game_over = True
            elif len(state.snake.body) >= state.config.width * state.config.height:
                state.won = True
                state.game_over = True

        return state

    def _spawn_food(self, snake: Snake, config: GameConfig) -> Food:
        """Spawn food at a random free cell."""
        occupied = set((p.x, p.y) for p in snake.body)
        free_cells = [
            (x, y)
            for x in range(config.width)
            for y in range(config.height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            # Board is full; game will be won on next move
            return Food(position=Point(-1, -1))
        x, y = random.choice(free_cells)
        return Food(position=Point(x, y))

    @staticmethod
    def _is_reverse(current: Direction, new: Direction) -> bool:
        """Check if the new direction is opposite to the current one."""
        opposites = {
            Direction.UP: Direction.DOWN,
            Direction.DOWN: Direction.UP,
            Direction.LEFT: Direction.RIGHT,
            Direction.RIGHT: Direction.LEFT,
        }
        return opposites[current] == new

    @staticmethod
    def _hits_self(snake: Snake) -> bool:
        """Check if the snake's head collides with its body."""
        head = snake.head
        # Ignore the tail if it's about to move (unless growing)
        body_to_check = snake.body[1:]
        if snake.grow_pending == 0 and body_to_check:
            body_to_check = body_to_check[:-1]
        return any(p == head for p in body_to_check)