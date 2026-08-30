"""Core Snake game logic.

Handles the game state, movement, collision detection, food spawning,
win/lose conditions, and the main update loop.
"""
from typing import List, Optional, Tuple

from .constants import (
    GRID_WIDTH,
    GRID_HEIGHT,
    INITIAL_SNAKE_LENGTH,
    START_X,
    START_Y,
    INITIAL_DIRECTION,
    DIRECTION_DELTAS,
)
from .input_handler import Direction, InputHandler
from .scoring import ScoreManager


class SnakeGame:
    """Encapsulates the state and rules of the Snake game."""

    def __init__(
        self,
        grid_width: int = GRID_WIDTH,
        grid_height: int = GRID_HEIGHT,
        initial_length: int = INITIAL_SNAKE_LENGTH,
    ) -> None:
        """Initialize a new game.

        Args:
            grid_width: Number of columns.
            grid_height: Number of rows.
            initial_length: Starting snake length.

        Raises:
            ValueError: If dimensions or initial length are invalid.
        """
        if grid_width <= 0 or grid_height <= 0:
            raise ValueError("Grid dimensions must be positive")
        if initial_length <= 0 or initial_length > grid_width * grid_height:
            raise ValueError("Initial snake length must be valid for the grid")

        self.grid_width = grid_width
        self.grid_height = grid_height
        self.initial_length = initial_length

        self._reset()

    def _reset(self) -> None:
        """Reset the game to its initial state."""
        # Snake is a list of (x, y) coordinates, head first
        self.snake: List[Tuple[int, int]] = []
        self.direction: Direction = Direction(INITIAL_DIRECTION)
        self.score_manager = ScoreManager()
        self.game_over = False
        self._spawn_initial_snake()
        self._spawn_food()

    def _spawn_initial_snake(self) -> None:
        """Place the snake in the center, extending to the left."""
        start_x = START_X
        start_y = START_Y
        self.snake = [(start_x - i, start_y) for i in range(self.initial_length)]
        # Ensure all positions are within bounds
        if any(x < 0 for x, _ in self.snake):
            # If starting position would be off-grid, shift right
            offset = -min(x for x, _ in self.snake)
            self.snake = [(x + offset, y) for x, y in self.snake]

    def _spawn_food(self) -> None:
        """Place food on a random empty cell."""
        occupied = set(self.snake)
        empty_cells = [
            (x, y)
            for x in range(self.grid_width)
            for y in range(self.grid_height)
            if (x, y) not in occupied
        ]
        if not empty_cells:
            # No empty cells -> snake fills grid -> win condition
            self.game_over = True
            self.win = True
            self.food = None
            return
        import random
        self.food: Optional[Tuple[int, int]] = random.choice(empty_cells)

    def handle_input(self, key: str) -> None:
        """Process a player input key.

        Args:
            key: The raw key string (e.g., 'w', 'arrow_up').
        """
        if self.game_over:
            return
        new_dir = InputHandler.parse_key(key)
        if new_dir is None:
            return  # Ignore invalid keys
        if InputHandler.validate_direction(self.direction, new_dir):
            self.direction = new_dir

    def update(self) -> None:
        """Advance the game by one tick (move snake, check collisions)."""
        if self.game_over:
            return

        head_x, head_y = self.snake[0]
        dx, dy = DIRECTION_DELTAS[self.direction.value]
        new_head = (head_x + dx, head_y + dy)

        # Check wall collision
        if not (0 <= new_head[0] < self.grid_width and 0 <= new_head[1] < self.grid_height):
            self._end_game(win=False)
            return

        # Check self-collision (excluding the tail if it's about to move)
        will_eat = self.food is not None and new_head == self.food
        body_to_check = self.snake[:-1] if not will_eat else self.snake
        if new_head in body_to_check:
            self._end_game(win=False)
            return

        # Move snake
        self.snake.insert(0, new_head)

        if will_eat:
            # Grow: do not remove tail
            self.score_manager.add_food_score()
            self._spawn_food()
            # Check win condition (snake fills grid)
            if len(self.snake) == self.grid_width * self.grid_height:
                self._end_game(win=True)
        else:
            # Remove tail
            self.snake.pop()

    def _end_game(self, win: bool) -> None:
        """Set game over flag and record win/lose."""
        self.game_over = True
        self.win = win

    def get_state(self) -> dict:
        """Return a snapshot of the current game state (for rendering or UI)."""
        return {
            "snake": list(self.snake),
            "food": self.food,
            "score": self.score_manager.score,
            "game_over": self.game_over,
            "win": getattr(self, "win", False),
            "grid_width": self.grid_width,
            "grid_height": self.grid_height,
            "direction": self.direction.value,
        }

    def run_game_loop(self, render_callback=None, tick_rate: float = 10.0) -> None:
        """Run the main game loop until game over.

        Args:
            render_callback: Optional callable that receives the state dict.
            tick_rate: Updates per second.
        """
        import time

        interval = 1.0 / tick_rate
        while not self.game_over:
            start_time = time.time()
            self.update()
            if render_callback:
                render_callback(self.get_state())
            # Sleep to maintain tick rate
            elapsed = time.time() - start_time
            if elapsed < interval:
                time.sleep(interval - elapsed)

    # Convenience property for score
    @property
    def score(self) -> int:
        return self.score_manager.score


# Usage example:
if __name__ == "__main__":
    game = SnakeGame()
    # Simulate a few moves
    game.handle_input("d")  # move right
    game.update()
    print(game.get_state())