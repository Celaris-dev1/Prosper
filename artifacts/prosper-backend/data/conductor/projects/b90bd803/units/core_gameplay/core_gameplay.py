"""
Core gameplay logic for Snake Micro.
Encapsulates the game state, movement, collision detection, scoring, and win/lose conditions.
This is a pure service module with no UI dependencies.
"""

import random
from typing import List, Tuple, Dict, Optional

# Direction constants as (dx, dy) deltas
DIRECTIONS = {
    'up': (0, -1),
    'down': (0, 1),
    'left': (-1, 0),
    'right': (1, 0)
}

class SnakeGame:
    """
    A complete Snake game engine.
    Usage:
        game = SnakeGame(width=20, height=20)
        game.set_direction('up')
        game.step()
        state = game.get_state()
    """

    def __init__(self, width: int = 20, height: int = 20, initial_length: int = 3, wrap: bool = False):
        """
        Initialize a new game.

        Args:
            width: Grid width (number of columns). Must be > 0.
            height: Grid height (number of rows). Must be > 0.
            initial_length: Starting snake length. Must be >= 1 and <= width.
            wrap: If True, snake wraps around walls; otherwise hitting a wall ends the game.

        Raises:
            ValueError: If dimensions or initial length are invalid.
        """
        if width <= 0 or height <= 0:
            raise ValueError("Width and height must be positive integers.")
        if initial_length < 1 or initial_length > width:
            raise ValueError("Initial length must be between 1 and width.")

        self.width = width
        self.height = height
        self.wrap = wrap
        self.reset(initial_length)

    def reset(self, initial_length: Optional[int] = None) -> None:
        """
        Reset the game to a fresh state.

        Args:
            initial_length: Optionally override the initial snake length.
        """
        if initial_length is None:
            initial_length = self._initial_length if hasattr(self, '_initial_length') else 3
        if not (1 <= initial_length <= self.width):
            raise ValueError("Initial length must be between 1 and width.")

        self._initial_length = initial_length
        # Place snake horizontally centered, moving right.
        start_x = (self.width - initial_length) // 2
        start_y = self.height // 2
        self.snake: List[Tuple[int, int]] = [
            (start_x + i, start_y) for i in range(initial_length)
        ]
        self.direction = 'right'  # Current movement direction
        self.score = 0
        self.game_over = False
        self.win = False
        self._place_food()

    def _place_food(self) -> None:
        """
        Place food on a random free cell. If no free cells exist, set win condition.
        """
        occupied = set(self.snake)
        free_cells = [
            (x, y) for x in range(self.width) for y in range(self.height)
            if (x, y) not in occupied
        ]
        if not free_cells:
            # Snake fills the entire grid -> win
            self.win = True
            self.game_over = True
            self.food = None
            return
        self.food = random.choice(free_cells)

    def set_direction(self, direction: str) -> None:
        """
        Change the snake's direction if valid.

        Args:
            direction: One of 'up', 'down', 'left', 'right'.

        Raises:
            ValueError: If direction is not one of the four cardinal directions.
        """
        if direction not in DIRECTIONS:
            raise ValueError(f"Invalid direction '{direction}'. Must be one of {list(DIRECTIONS.keys())}.")

        # Prevent reversing into itself unless snake length is 1.
        if len(self.snake) > 1:
            opposite = {'up': 'down', 'down': 'up', 'left': 'right', 'right': 'left'}
            if direction == opposite[self.direction]:
                # Ignore reverse direction (do not raise, just ignore)
                return

        self.direction = direction

    def step(self) -> None:
        """
        Advance the game by one tick. Moves the snake, checks collisions, handles food.
        No-op if game is already over.
        """
        if self.game_over:
            return

        # Compute new head position
        dx, dy = DIRECTIONS[self.direction]
        head_x, head_y = self.snake[0]
        new_head = (head_x + dx, head_y + dy)

        # Wall handling
        if self.wrap:
            # Wrap around
            new_head = (new_head[0] % self.width, new_head[1] % self.height)
        else:
            # Check boundaries
            if not (0 <= new_head[0] < self.width and 0 <= new_head[1] < self.height):
                self.game_over = True
                return

        # Determine if food is eaten
        eating = (new_head == self.food)

        # Collision check with body.
        # If eating, tail stays; otherwise tail moves, so we exclude the last segment.
        if eating:
            collision_body = new_head in self.snake
        else:
            # Exclude tail because it will move away
            collision_body = new_head in self.snake[:-1]

        if collision_body:
            self.game_over = True
            return

        # Move snake
        self.snake.insert(0, new_head)
        if not eating:
            self.snake.pop()  # Remove tail
        else:
            # Increase score and place new food
            self.score += 1
            self._place_food()
            if self.win:
                # Food placement triggered win (grid full)
                return

    def get_state(self) -> Dict:
        """
        Return a snapshot of the current game state for rendering or UI.

        Returns:
            dict with keys:
                - snake: list of (x,y) tuples, head first
                - food: (x,y) tuple or None if win
                - score: int
                - game_over: bool
                - win: bool
                - direction: current direction string
                - width, height: grid dimensions
        """
        return {
            'snake': list(self.snake),
            'food': self.food,
            'score': self.score,
            'game_over': self.game_over,
            'win': self.win,
            'direction': self.direction,
            'width': self.width,
            'height': self.height
        }

    def __repr__(self) -> str:
        return (f"SnakeGame(width={self.width}, height={self.height}, "
                f"score={self.score}, game_over={self.game_over})")


# -----------------------------------------------------------------------------
# Usage example (commented out):
# if __name__ == '__main__':
#     game = SnakeGame(10, 10)
#     game.set_direction('down')
#     game.step()
#     print(game.get_state())
# -----------------------------------------------------------------------------