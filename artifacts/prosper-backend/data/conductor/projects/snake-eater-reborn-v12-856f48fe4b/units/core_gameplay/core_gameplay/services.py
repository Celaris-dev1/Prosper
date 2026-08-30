"""Core game engine for Snake Eater Reborn."""
from __future__ import annotations

import random
from typing import Dict, Optional

from .models import (
    Direction,
    GameConfig,
    GameState,
    GameStatus,
    Point,
)


class GameService:
    """Manages game instances and the game loop."""

    def __init__(self) -> None:
        self._games: Dict[str, GameState] = {}

    def create_game(self, config: Optional[GameConfig] = None) -> GameState:
        """Create a new game with the given configuration."""
        cfg = config or GameConfig()
        game = GameState(config=cfg)
        # Place snake in the middle, moving right by default
        start_x = cfg.board_width // 2
        start_y = cfg.board_height // 2
        game.snake = [
            Point(start_x - i, start_y) for i in range(cfg.initial_snake_length)
        ]
        game.direction = cfg.initial_direction
        game.food = self._place_food(game)
        self._games[game.game_id] = game
        return game

    def get_game(self, game_id: str) -> Optional[GameState]:
        """Retrieve a game by ID."""
        return self._games.get(game_id)

    def move(self, game_id: str, direction: Direction) -> Optional[GameState]:
        """Process a move for the given game."""
        game = self._games.get(game_id)
        if game is None:
            return None
        if game.status != GameStatus.ACTIVE:
            return game

        # Prevent reversing into itself
        if self._is_opposite(direction, game.direction):
            direction = game.direction

        game.direction = direction
        game.moves += 1

        head = game.snake[0]
        new_head = self._next_position(head, direction, game.config)

        # Wall collision
        if not self._is_within_bounds(new_head, game.config):
            game.status = GameStatus.LOST
            return game

        # Self collision (excluding tail if it will move)
        will_eat = new_head == game.food
        body_to_check = game.snake[:-1] if not will_eat else game.snake
        if new_head in body_to_check:
            game.status = GameStatus.LOST
            return game

        # Move snake
        game.snake.insert(0, new_head)

        if will_eat:
            game.score += 1
            # Check win condition
            if self._check_win(game):
                game.status = GameStatus.WON
                return game
            game.food = self._place_food(game)
        else:
            game.snake.pop()

        return game

    def delete_game(self, game_id: str) -> bool:
        """Remove a game from the store."""
        if game_id in self._games:
            del self._games[game_id]
            return True
        return False

    def _place_food(self, game: GameState) -> Point:
        """Place food on a free cell."""
        occupied = set(game.snake)
        free_cells = [
            Point(x, y)
            for x in range(game.config.board_width)
            for y in range(game.config.board_height)
            if Point(x, y) not in occupied
        ]
        if not free_cells:
            # Board is full; game should have been won already
            raise RuntimeError("No free cells for food")
        return random.choice(free_cells)

    def _next_position(
        self, head: Point, direction: Direction, config: GameConfig
    ) -> Point:
        """Compute the next head position given a direction."""
        if direction == Direction.UP:
            return Point(head.x, head.y - 1)
        if direction == Direction.DOWN:
            return Point(head.x, head.y + 1)
        if direction == Direction.LEFT:
            return Point(head.x - 1, head.y)
        if direction == Direction.RIGHT:
            return Point(head.x + 1, head.y)
        # Should never reach here
        raise ValueError(f"Invalid direction: {direction}")

    def _is_within_bounds(self, point: Point, config: GameConfig) -> bool:
        return (
            0 <= point.x < config.board_width
            and 0 <= point.y < config.board_height
        )

    def _is_opposite(self, a: Direction, b: Direction) -> bool:
        """Check if two directions are opposite."""
        return (a == Direction.UP and b == Direction.DOWN) or (
            a == Direction.DOWN and b == Direction.UP
        ) or (a == Direction.LEFT and b == Direction.RIGHT) or (
            a == Direction.RIGHT and b == Direction.LEFT
        )

    def _check_win(self, game: GameState) -> bool:
        """Determine if the game has been won."""
        if game.config.win_length is not None:
            return len(game.snake) >= game.config.win_length
        # Win when snake fills the entire board
        return len(game.snake) == game.config.board_width * game.config.board_height