"""
Core gameplay for Snake Micro v2.

This module implements the primary game loop, player input handling,
win/lose conditions, and scoring. It is designed as a self-contained
service that can be driven by any frontend (CLI, GUI, web, etc.).
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from typing import List, Optional, Tuple, Dict, Any

# Direction vectors
DIRECTIONS = {
    "up": (0, -1),
    "down": (0, 1),
    "left": (-1, 0),
    "right": (1, 0),
}

# Opposite direction mapping to prevent reversing into itself
OPPOSITE = {
    "up": "down",
    "down": "up",
    "left": "right",
    "right": "left",
}


@dataclass
class GameState:
    """Immutable snapshot of the current game state for rendering."""
    snake: List[Tuple[int, int]]
    food: Tuple[int, int]
    score: int
    game_over: bool
    width: int
    height: int


class SnakeGame:
    """
    Core game engine for a snake game.

    Handles the game state, input validation, movement, collision detection,
    and scoring. The game runs on a discrete grid.
    """

    def __init__(self, width: int = 20, height: int = 20, seed: Optional[int] = None) -> None:
        """
        Initialize a new game.

        Args:
            width: Grid width (number of columns). Must be >= 5.
            height: Grid height (number of rows). Must be >= 5.
            seed: Optional random seed for reproducible food placement.

        Raises:
            ValueError: If width or height are too small.
        """
        if width < 5 or height < 5:
            raise ValueError("Grid dimensions must be at least 5x5.")

        self.width = width
        self.height = height
        self.rng = random.Random(seed)  # Use own RNG for testability

        self.reset()

    def reset(self) -> None:
        """Reset the game to its initial state."""
        # Snake starts in the middle, length 3, moving right.
        mid_x = self.width // 2
        mid_y = self.height // 2
        self.snake = [(mid_x, mid_y), (mid_x - 1, mid_y), (mid_x - 2, mid_y)]
        self.direction = "right"
        self.score = 0
        self.game_over = False
        self._place_food()

    def _place_food(self) -> None:
        """Place food at a random free cell."""
        occupied = set(self.snake)
        free_cells = [
            (x, y)
            for x in range(self.width)
            for y in range(self.height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            # Win condition: snake fills the grid.
            self.game_over = True
            self.food = (-1, -1)  # Sentinel
            return
        self.food = self.rng.choice(free_cells)

    def handle_input(self, direction: str) -> bool:
        """
        Process player input to change the snake's direction.

        Args:
            direction: One of "up", "down", "left", "right".

        Returns:
            True if the direction was accepted and applied, False otherwise.

        The direction is ignored if:
            - The game is already over.
            - The direction is invalid.
            - The direction is the opposite of the current one (would reverse).
        """
        if self.game_over:
            return False

        direction = direction.lower()
        if direction not in DIRECTIONS:
            return False

        # Prevent reversing into itself
        if self.direction and direction == OPPOSITE[self.direction]:
            return False

        self.direction = direction
        return True

    def step(self) -> None:
        """
        Advance the game by one tick.

        Moves the snake in the current direction, checks for collisions,
        and updates score if food is eaten. Sets game_over on collision.
        """
        if self.game_over:
            return

        # Compute new head position
        dx, dy = DIRECTIONS[self.direction]
        head_x, head_y = self.snake[0]
        new_head = (head_x + dx, head_y + dy)

        # Check wall collision
        if not (0 <= new_head[0] < self.width and 0 <= new_head[1] < self.height):
            self.game_over = True
            return

        # Check self collision (ignore tail if we will move it)
        # The snake moves: new head + remove tail unless eating.
        will_eat = new_head == self.food
        collision_body = self.snake[:-1] if will_eat else self.snake
        if new_head in collision_body:
            self.game_over = True
            return

        # Move snake
        self.snake.insert(0, new_head)
        if will_eat:
            self.score += 1
            # Keep tail (snake grows)
            self._place_food()
            # Check win condition (grid full)
            if self.game_over:
                return
        else:
            self.snake.pop()

    def get_state(self) -> GameState:
        """
        Return a snapshot of the current game state.

        Returns:
            GameState object containing snake positions, food location,
            score, game_over flag, and grid dimensions.
        """
        return GameState(
            snake=list(self.snake),
            food=self.food,
            score=self.score,
            game_over=self.game_over,
            width=self.width,
            height=self.height,
        )

    def is_game_over(self) -> bool:
        """Return True if the game has ended (collision or win)."""
        return self.game_over


# ===== Usage Example =====
if __name__ == "__main__":
    # Simple CLI simulation
    game = SnakeGame(10, 10)
    print("Initial state:", game.get_state())

    # Move right (already moving right, no change)
    game.handle_input("right")
    game.step()
    print("After step:", game.get_state())

    # Turn down
    game.handle_input("down")
    game.step()
    print("After turning down:", game.get_state())

    # Invalid direction
    print("Invalid input accepted?", game.handle_input("sideways"))

    # Keep going until game over (for demo)
    while not game.is_game_over():
        game.step()
    print("Game over! Final score:", game.get_state().score)