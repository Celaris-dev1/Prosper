import random
from typing import List, Dict, Tuple, Optional

from powerups.enums import PowerupType
from powerups.models import Powerup

class PowerupService:
    """
    Manages the generation, application, and lifecycle of power-ups in the game.
    """
    def __init__(self, grid_width: int, grid_height: int, random_seed: Optional[int] = None):
        if not isinstance(grid_width, int) or grid_width <= 0:
            raise ValueError("grid_width must be a positive integer.")
        if not isinstance(grid_height, int) or grid_height <= 0:
            raise ValueError("grid_height must be a positive integer.")

        self._grid_width = grid_width
        self._grid_height = grid_height
        self._rng = random.Random(random_seed) if random_seed is not None else random.Random()

        # Configuration for different power-up types
        self._powerup_configs = {
            PowerupType.SLOW: {"duration": 5.0, "effect_value": 0.5},  # 50% speed
            PowerupType.SHIELD: {"duration": 7.0, "effect_value": 1.0}, # 7 seconds invulnerability
            PowerupType.GROW: {"duration": 0.0, "effect_value": 3.0},  # Grow by 3 segments instantly
            PowerupType.SPEED: {"duration": 5.0, "effect_value": 1.5}, # 150% speed
        }
        self._powerup_spawn_chance = 0.1 # 10% chance to spawn a powerup per game tick/event

    def _get_random_position(self, occupied_positions: List[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        """
        Generates a random, unoccupied position within the game grid.
        """
        available_positions = []
        for x in range(self._grid_width):
            for y in range(self._grid_height):
                pos = (x, y)
                if pos not in occupied_positions:
                    available_positions.append(pos)

        if not available_positions:
            return None # No space left

        return self._rng.choice(available_positions)

    def generate_powerup(self, occupied_positions: List[Tuple[int, int]]) -> Optional[Powerup]:
        """
        Attempts to generate a new power-up at a random, unoccupied position.
        Returns a Powerup object if successful, otherwise None.
        """
        if not isinstance(occupied_positions, list) or \
           not all(isinstance(p, tuple) and len(p) == 2 and all(isinstance(c, int) for c in p) for p in occupied_positions):
            raise ValueError("occupied_positions must be a list of (int, int) tuples.")

        if self._rng.random() < self._powerup_spawn_chance:
            position = self._get_random_position(occupied_positions)
            if position:
                powerup_type = self._rng.choice(list(PowerupType))
                config = self._powerup_configs.get(powerup_type, {})
                return Powerup(
                    type=powerup_type,
                    position=position,
                    duration=config.get("duration", 0.0),
                    effect_value=config.get("effect_value", 0.0)
                )
        return None

    def apply_powerup_effect(self, powerup: Powerup, snake_state: Dict) -> Dict:
        """
        Applies the immediate effect of a power-up to the snake's state.
        Returns the updated snake_state.
        Note: This method handles immediate effects. Timed effects need to be managed
              by the game loop or a separate active power-up manager.
        """
        if not isinstance(powerup, Powerup):
            raise ValueError("powerup must be an instance of Powerup.")
        if not isinstance(snake_state, dict):
            raise ValueError("snake_state must be a dictionary.")

        updated_snake_state = snake_state.copy()

        if powerup.type == PowerupType.GROW:
            # Assuming snake_state has a 'length' or similar attribute
            updated_snake_state['length'] = updated_snake_state.get('length', 0) + int(powerup.effect_value)
        elif powerup.type == PowerupType.SLOW:
            # This is an immediate effect, but also has a duration.
            # The game loop would need to track active SLOW powerups and apply the speed multiplier.
            # For immediate application, we might set a flag or initial speed modifier.
            updated_snake_state['speed_multiplier'] = powerup.effect_value
            updated_snake_state['active_slow_powerup'] = True # Flag for game loop to manage duration
        elif powerup.type == PowerupType.SPEED:
            updated_snake_state['speed_multiplier'] = powerup.effect_value
            updated_snake_state['active_speed_powerup'] = True
        elif powerup.type == PowerupType.SHIELD:
            updated_snake_state['is_shielded'] = True
            updated_snake_state['active_shield_powerup'] = True # Flag for game loop to manage duration

        return updated_snake_state

    def update_active_powerups(self, active_powerups: List[Dict], delta_time: float) -> List[Dict]:
        """
        Updates the remaining duration of active power-ups and removes expired ones.
        Each item in active_powerups is expected to be a dictionary like:
        {'powerup_id': str, 'type': PowerupType, 'remaining_duration': float, 'effect_value': float}
        """
        if not isinstance(active_powerups, list):
            raise ValueError("active_powerups must be a list.")
        if not isinstance(delta_time, (int, float)) or delta_time < 0:
            raise ValueError("delta_time must be a non-negative number.")

        updated_active_powerups = []
        for pu_data in active_powerups:
            if not isinstance(pu_data, dict) or 'remaining_duration' not in pu_data:
                # Skip malformed entries, or raise an error depending on strictness
                continue

            pu_data['remaining_duration'] -= delta_time
            if pu_data['remaining_duration'] > 0:
                updated_active_powerups.append(pu_data)
            # Else, the power-up has expired and is not added to the new list.
            # The game loop would then need to revert its effects.

        return updated_active_powerups

    def get_powerup_config(self, powerup_type: PowerupType) -> Dict:
        """Returns the configuration for a specific power-up type."""
        if not isinstance(powerup_type, PowerupType):
            raise ValueError("powerup_type must be an instance of PowerupType.")
        return self._powerup_configs.get(powerup_type, {})