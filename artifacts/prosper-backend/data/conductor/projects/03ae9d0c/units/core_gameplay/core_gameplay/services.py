"""Core game engine: movement, collision, scoring, win/lose."""
from __future__ import annotations

import random
from typing import Optional

from .models import Direction, Food, GameState, Point, Snake


class GameEngine:
    """Handles the game loop and rules."""

    def __init__(self, width: int = 20, height: int = 20, seed: Optional[int] = None) -> None:
        """Initialize a new game.

        Args:
            width: Grid width (>= 3).
            height: Grid height (>= 3).
            seed: Optional RNG seed for deterministic food placement.

        Raises:
            ValueError: If width or height are too small.
        """
        if width < 3 or height < 3:
            raise ValueError("Grid dimensions must be at least 3x3.")
        self.width = width
        self.height = height
        self._rng = random.Random(seed)
        self.state = self._new_game()

    def _new_game(self) -> GameState:
        """Create a fresh game state with snake centered and food placed."""
        start_x = self.width // 2
        start_y = self.height // 2
        snake = Snake(body=[
            Point(start_x, start_y),
            Point(start_x - 1, start_y),
            Point(start_x - 2, start_y),
        ])
        food = Food(self._random_free_point(snake.body))
        return GameState(
            width=self.width,
            height=self.height,
            snake=snake,
            food=food,
            direction=Direction.RIGHT,
        )

    def _random_free_point(self, occupied: list[Point]) -> Point:
        """Return a random point not in occupied."""
        free = [
            Point(x, y)
            for x in range(self.width)
            for y in range(self.height)
            if Point(x, y) not in occupied
        ]
        if not free:
            raise RuntimeError("No free cells left (should be a win).")
        return self._rng.choice(free)

    def change_direction(self, new_direction: Direction) -> None:
        """Change direction if not reversing.

        Args:
            new_direction: Desired direction.

        Raises:
            ValueError: If direction is None or reversing.
        """
        if new_direction is None:
            raise ValueError("Direction cannot be None.")
        if self.state.game_over or self.state.win:
            return
        current = self.state.direction
        # Prevent reversing (e.g., UP then DOWN)
        if (current.value[0] + new_direction.value[0] == 0 and
                current.value[1] + new_direction.value[1] == 0):
            raise ValueError("Cannot reverse direction.")
        self.state.direction = new_direction

    def step(self) -> None:
        """Advance the game by one tick."""
        if self.state.game_over or self.state.win:
            return

        direction = self.state.direction
        head = self.state.snake.head
        new_head = Point(head.x + direction.value[0], head.y + direction.value[1])

        # Wall collision
        if not (0 <= new_head.x < self.width and 0 <= new_head.y < self.height):
            self.state.game_over = True
            return

        # Self collision (ignore tail if not growing)
        body = self.state.snake.body
        will_grow = new_head == self.state.food.position
        collision_body = body[:-1] if not will_grow else body
        if new_head in collision_body:
            self.state.game_over = True
            return

        # Move snake
        self.state.snake.move(new_head, grow=will_grow)

        # Food consumption
        if will_grow:
            self.state.score += 10
            # Check win condition: snake fills entire grid
            if len(self.state.snake.body) == self.width * self.height:
                self.state.win = True
                return
            self.state.food = Food(self._random_free_point(self.state.snake.body))

    def get_state(self) -> GameState:
        """Return a copy of the current state (for external use)."""
        import copy
        return copy.deepcopy(self.state)