import random
from typing import List, Tuple, Set

from obstacles.models import Obstacle

class ObstacleGenerator:
    """
    Generates a set of obstacles for the game board.
    """

    def __init__(self, max_obstacles_per_level: int = 5):
        """
        Initializes the ObstacleGenerator.

        Args:
            max_obstacles_per_level: The maximum number of obstacles to generate
                                     per level, increasing with level.
        """
        if not isinstance(max_obstacles_per_level, int) or max_obstacles_per_level <= 0:
            raise ValueError("max_obstacles_per_level must be a positive integer.")
        self._max_obstacles_per_level = max_obstacles_per_level

    def generate_obstacles(
        self,
        board_width: int,
        board_height: int,
        level: int,
        snake_body: List[Tuple[int, int]],
        food_position: Tuple[int, int],
    ) -> List[Obstacle]:
        """
        Generates a list of obstacles for the current game state.

        Obstacles are placed randomly, ensuring they do not overlap with
        the snake's body or the food position.

        Args:
            board_width: The width of the game board.
            board_height: The height of the game board.
            level: The current game level, influencing the number of obstacles.
            snake_body: A list of (x, y) tuples representing the snake's body segments.
            food_position: An (x, y) tuple representing the food's position.

        Returns:
            A list of Obstacle objects.
        """
        if not all(isinstance(arg, int) and arg > 0 for arg in [board_width, board_height, level]):
            raise ValueError("board_width, board_height, and level must be positive integers.")
        if not isinstance(snake_body, list) or not all(isinstance(s, tuple) and len(s) == 2 for s in snake_body):
            raise TypeError("snake_body must be a list of (x, y) tuples.")
        if not isinstance(food_position, tuple) or len(food_position) != 2:
            raise TypeError("food_position must be an (x, y) tuple.")

        occupied_positions: Set[Tuple[int, int]] = set(snake_body)
        occupied_positions.add(food_position)

        num_obstacles = min(level, self._max_obstacles_per_level)
        obstacles: List[Obstacle] = []

        attempts = 0
        max_attempts_per_obstacle = board_width * board_height * 2 # Prevent infinite loops on full board

        while len(obstacles) < num_obstacles and attempts < max_attempts_per_obstacle * num_obstacles:
            x = random.randint(0, board_width - 1)
            y = random.randint(0, board_height - 1)
            new_pos = (x, y)

            if new_pos not in occupied_positions:
                obstacles.append(Obstacle(x, y))
                occupied_positions.add(new_pos)
            attempts += 1

        return obstacles