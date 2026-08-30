import random
from typing import List, Tuple, Optional, Any
from .models import Powerup, PowerupType
from .effects import apply_powerup_effect

class PowerupManager:
    """
    Manages the generation, placement, and collection of power-ups in the game.
    """
    def __init__(self, grid_width: int, grid_height: int,
                 powerup_spawn_chance: float = 0.1,
                 powerup_duration_base: float = 5.0):
        """
        Initializes the PowerupManager.

        Args:
            grid_width: The width of the game grid.
            grid_height: The height of the game grid.
            powerup_spawn_chance: Probability (0.0-1.0) of a powerup spawning.
            powerup_duration_base: Base duration for time-limited powerups.
        """
        if not isinstance(grid_width, int) or grid_width <= 0:
            raise ValueError("grid_width must be a positive integer.")
        if not isinstance(grid_height, int) or grid_height <= 0:
            raise ValueError("grid_height must be a positive integer.")
        if not isinstance(powerup_spawn_chance, (int, float)) or not (0.0 <= powerup_spawn_chance <= 1.0):
            raise ValueError("powerup_spawn_chance must be between 0.0 and 1.0.")
        if not isinstance(powerup_duration_base, (int, float)) or powerup_duration_base <= 0:
            raise ValueError("powerup_duration_base must be a positive number.")

        self._grid_width = grid_width
        self._grid_height = grid_height
        self._powerup_spawn_chance = powerup_spawn_chance
        self._powerup_duration_base = powerup_duration_base
        self._active_powerups: List[Powerup] = []

    def _generate_random_position(self, occupied_positions: List[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        """
        Generates a random unoccupied position on the grid.

        Args:
            occupied_positions: A list of positions that are currently occupied
                                (e.g., by snake body, food, obstacles).

        Returns:
            A tuple (x, y) for the new position, or None if no free position is found.
        """
        available_positions = []
        for x in range(self._grid_width):
            for y in range(self._grid_height):
                pos = (x, y)
                if pos not in occupied_positions:
                    available_positions.append(pos)

        if not available_positions:
            return None
        return random.choice(available_positions)

    def _choose_random_powerup_type(self) -> PowerupType:
        """
        Randomly selects a power-up type.
        Can be extended with weighted probabilities for different powerups.
        """
        return random.choice(list(PowerupType))

    def try_spawn_powerup(self, occupied_positions: List[Tuple[int, int]]) -> Optional[Powerup]:
        """
        Attempts to spawn a new power-up based on the spawn chance.

        Args:
            occupied_positions: Positions currently occupied by other game elements.

        Returns:
            The newly spawned Powerup object, or None if no powerup is spawned.
        """
        if random.random() < self._powerup_spawn_chance:
            position = self._generate_random_position(occupied_positions)
            if position:
                powerup_type = self._choose_random_powerup_type()
                duration = self._powerup_duration_base if powerup_type in [PowerupType.SLOW_DOWN, PowerupType.SHIELD, PowerupType.SCORE_BOOST, PowerupType.SPEED_BOOST] else 0.0
                new_powerup = Powerup(powerup_type=powerup_type, position=position, duration=duration)
                self._active_powerups.append(new_powerup)
                return new_powerup
        return None

    def collect_powerup(self, snake_head_position: Tuple[int, int], target_object: Any) -> Optional[Powerup]:
        """
        Checks if the snake head has collided with any active power-up.
        If a collision occurs, the power-up is removed and its effect is applied.

        Args:
            snake_head_position: The current position of the snake's head.
            target_object: The object to which the power-up effect should be applied
                           (e.g., a snake instance or game state).

        Returns:
            The collected Powerup object, or None if no powerup was collected.
        """
        if not (isinstance(snake_head_position, tuple) and len(snake_head_position) == 2 and
                all(isinstance(coord, int) for coord in snake_head_position)):
            raise ValueError("snake_head_position must be a tuple of two integers (x, y).")

        collected_powerup = None
        for i, powerup in enumerate(self._active_powerups):
            if powerup.position == snake_head_position:
                collected_powerup = self._active_powerups.pop(i)
                apply_powerup_effect(collected_powerup.powerup_type, target_object, collected_powerup.duration)
                break
        return collected_powerup

    def get_active_powerups(self) -> List[Powerup]:
        """
        Returns a list of all currently active power-ups.
        """
        return list(self._active_powerups)

    def clear_powerups(self):
        """
        Removes all active power-ups from the manager.
        """
        self._active_powerups.clear()