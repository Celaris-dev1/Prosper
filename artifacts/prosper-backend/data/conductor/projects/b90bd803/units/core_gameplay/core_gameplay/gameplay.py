"""
Core Gameplay module for Snake Micro.

Implements the primary game loop logic, player input handling,
win/lose conditions, and scoring. This module is self-contained
and does not depend on other units.
"""

import random
import logging
from typing import List, Tuple, Dict, Optional

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Direction vectors: (dx, dy) where dx=0, dy=-1 is up (y increases downward)
UP = (0, -1)
DOWN = (0, 1)
LEFT = (-1, 0)
RIGHT = (1, 0)

# Opposite directions to prevent reversing into itself
OPPOSITE = {
    UP: DOWN,
    DOWN: UP,
    LEFT: RIGHT,
    RIGHT: LEFT
}


class SnakeGame:
    """
    A grid-based snake game engine.

    Attributes:
        width (int): Number of columns in the grid.
        height (int): Number of rows in the grid.
        snake (List[Tuple[int, int]]): Snake cells from head to tail.
        direction (Tuple[int, int]): Current movement direction.
        food (Tuple[int, int]): Current food position.
        score (int): Number of food items eaten.
        game_over (bool): True if the game has ended.
        win (bool): True if the snake filled the entire grid (win condition).
    """

    def __init__(self, width: int = 20, height: int = 20) -> None:
        """Initialize the game with given dimensions.

        Args:
            width: Grid width (columns). Must be > 0.
            height: Grid height (rows). Must be > 0.

        Raises:
            ValueError: If width or height are not positive integers.
        """
        if width <= 0 or height <= 0:
            raise ValueError("Width and height must be positive integers.")

        self.width = width
        self.height = height
        self.reset()

    def reset(self) -> None:
        """Reset the game to its initial state."""
        # Snake starts in the middle, length 3, moving right
        mid_x = self.width // 2
        mid_y = self.height // 2
        self.snake = [
            (mid_x, mid_y),
            (mid_x - 1, mid_y),
            (mid_x - 2, mid_y)
        ]
        self.direction = RIGHT
        self.score = 0
        self.game_over = False
        self.win = False
        self._place_food()

    def _place_food(self) -> None:
        """Place food on a random empty cell.

        If the snake occupies the entire grid, set win condition.
        If no empty cell is available (win), set win flag and do not place food.
        """
        occupied = set(self.snake)
        empty_cells = [
            (x, y)
            for y in range(self.height)
            for x in range(self.width)
            if (x, y) not in occupied
        ]

        if not empty_cells:
            # Snake filled the grid -> win
            self.win = True
            self.game_over = True
            logger.info("Snake filled the grid. Win!")
            return

        self.food = random.choice(empty_cells)
        logger.debug("Food placed at %s", self.food)

    def set_direction(self, new_direction: Tuple[int, int]) -> bool:
        """Change the snake's direction.

        Validates that the new direction is one of the four cardinal directions
        and is not the opposite of the current direction (to prevent instant reversal).

        Args:
            new_direction: A tuple (dx, dy) representing a direction.

        Returns:
            True if the direction was accepted, False otherwise.
        """
        if new_direction not in (UP, DOWN, LEFT, RIGHT):
            logger.warning("Invalid direction: %s", new_direction)
            return False

        if OPPOSITE[new_direction] == self.direction:
            logger.warning("Cannot reverse direction.")
            return False

        self.direction = new_direction
        logger.debug("Direction changed to %s", new_direction)
        return True

    def step(self) -> Dict[str, object]:
        """Advance the game by one tick.

        Moves the snake, checks collisions, eats food, and updates score.

        Returns:
            A dictionary with the current game state.
        """
        if self.game_over:
            logger.warning("Game already over. Call reset() to play again.")
            return self.get_state()

        # Compute new head position
        head_x, head_y = self.snake[0]
        dx, dy = self.direction
        new_head = (head_x + dx, head_y + dy)

        # Check wall collision
        if not (0 <= new_head[0] < self.width and 0 <= new_head[1] < self.height):
            self.game_over = True
            logger.info("Wall collision at %s. Game over.", new_head)
            return self.get_state()

        # Check self collision (head hitting body, excluding tail if moving without eating)
        # We allow moving into the tail if it's not growing (tail will move away)
        will_eat = (new_head == self.food)
        collision_body = self.snake[:-1] if not will_eat else self.snake
        if new_head in collision_body:
            self.game_over = True
            logger.info("Self collision at %s. Game over.", new_head)
            return self.get_state()

        # Move snake
        self.snake.insert(0, new_head)

        if will_eat:
            # Grow: do not remove tail
            self.score += 1
            logger.info("Food eaten. Score: %d", self.score)
            self._place_food()
            # If win condition triggered, game_over is set in _place_food
        else:
            # Remove tail
            self.snake.pop()

        logger.debug("Snake: %s", self.snake)
        return self.get_state()

    def get_state(self) -> Dict[str, object]:
        """Return the current game state.

        Returns:
            A dictionary with keys: snake (list of coordinates), food (coordinate),
            score (int), game_over (bool), win (bool), width, height.
        """
        return {
            "snake": list(self.snake),
            "food": self.food,
            "score": self.score,
            "game_over": self.game_over,
            "win": self.win,
            "width": self.width,
            "height": self.height
        }


# -----------------------------------------------------------------------------
# Usage example (commented out)
# -----------------------------------------------------------------------------
# if __name__ == "__main__":
#     game = SnakeGame(10, 10)
#     print("Initial state:", game.get_state())
#     # Move right (already moving right) -> no change
#     game.set_direction(RIGHT)
#     game.step()
#     print("After step:", game.get_state())
#     # Try to reverse -> should be rejected
#     game.set_direction(LEFT)
#     print("Direction after rejected reverse:", game.direction)
#     # Simulate a few moves
#     for _ in range(5):
#         game.step()
#     print("Final state:", game.get_state())