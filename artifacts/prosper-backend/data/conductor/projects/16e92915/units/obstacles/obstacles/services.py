from typing import List, Tuple, Optional

from obstacles.models import Obstacle
from obstacles.generator import ObstacleGenerator

class ObstacleService:
    """
    Manages obstacles on the game board, including generation and collision detection.
    """

    def __init__(self, generator: Optional[ObstacleGenerator] = None):
        """
        Initializes the ObstacleService.

        Args:
            generator: An optional ObstacleGenerator instance. If None, a default
                       ObstacleGenerator will be created.
        """
        self._generator = generator if generator is not None else ObstacleGenerator()
        self._current_obstacles: List[Obstacle] = []

    def generate_new_obstacles(
        self,
        board_width: int,
        board_height: int,
        level: int,
        snake_body: List[Tuple[int, int]],
        food_position: Tuple[int, int],
    ) -> List[Obstacle]:
        """
        Generates a new set of obstacles and updates the service's internal state.

        Args:
            board_width: The width of the game board.
            board_height: The height of the game board.
            level: The current game level.
            snake_body: A list of (x, y) tuples representing the snake's body segments.
            food_position: An (x, y) tuple representing the food's position.

        Returns:
            The newly generated list of Obstacle objects.
        """
        if not all(isinstance(arg, int) and arg > 0 for arg in [board_width, board_height, level]):
            raise ValueError("board_width, board_height, and level must be positive integers.")
        if not isinstance(snake_body, list) or not all(isinstance(s, tuple) and len(s) == 2 for s in snake_body):
            raise TypeError("snake_body must be a list of (x, y) tuples.")
        if not isinstance(food_position, tuple) or len(food_position) != 2:
            raise TypeError("food_position must be an (x, y) tuple.")

        self._current_obstacles = self._generator.generate_obstacles(
            board_width, board_height, level, snake_body, food_position
        )
        return self._current_obstacles

    def get_current_obstacles(self) -> List[Obstacle]:
        """
        Returns the list of obstacles currently on the board.
        """
        return list(self._current_obstacles) # Return a copy to prevent external modification

    def check_collision(self, position: Tuple[int, int]) -> bool:
        """
        Checks if a given position collides with any of the current obstacles.

        Args:
            position: An (x, y) tuple representing the position to check.

        Returns:
            True if a collision occurs, False otherwise.
        """
        if not isinstance(position, tuple) or len(position) != 2:
            raise TypeError("position must be an (x, y) tuple.")
        if not all(isinstance(coord, int) for coord in position):
            raise TypeError("position coordinates must be integers.")

        for obstacle in self._current_obstacles:
            if obstacle.to_tuple() == position:
                return True
        return False