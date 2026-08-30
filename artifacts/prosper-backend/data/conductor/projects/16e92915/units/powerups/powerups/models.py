from dataclasses import dataclass
from enum import Enum
from typing import Tuple

class PowerupType(Enum):
    """
    Defines the different types of power-ups available in the game.
    """
    SLOW_DOWN = "slow_down"       # Slows down the snake's movement speed
    SHIELD = "shield"             # Grants temporary invincibility
    SCORE_BOOST = "score_boost"   # Multiplies score gained for a duration
    GROW_FOOD = "grow_food"       # Spawns extra food items
    SPEED_BOOST = "speed_boost"   # Increases snake's movement speed (opposite of SLOW_DOWN)

@dataclass(frozen=True)
class Powerup:
    """
    Represents an active power-up in the game world.
    """
    powerup_type: PowerupType
    position: Tuple[int, int]
    duration: float = 0.0  # Duration in seconds, 0.0 for instant effect or indefinite until consumed

    def __post_init__(self):
        """
        Performs validation after initialization.
        """
        if not isinstance(self.powerup_type, PowerupType):
            raise ValueError("powerup_type must be an instance of PowerupType Enum.")
        if not (isinstance(self.position, tuple) and len(self.position) == 2 and
                all(isinstance(coord, int) for coord in self.position)):
            raise ValueError("position must be a tuple of two integers (x, y).")
        if not isinstance(self.duration, (int, float)) or self.duration < 0:
            raise ValueError("duration must be a non-negative number.")

    def to_dict(self):
        """
        Converts the Powerup object to a dictionary.
        """
        return {
            "powerup_type": self.powerup_type.value,
            "position": self.position,
            "duration": self.duration,
        }

    @classmethod
    def from_dict(cls, data: dict):
        """
        Creates a Powerup object from a dictionary.
        """
        powerup_type_str = data.get("powerup_type")
        if not powerup_type_str:
            raise ValueError("Missing 'powerup_type' in data.")
        try:
            powerup_type = PowerupType(powerup_type_str)
        except ValueError:
            raise ValueError(f"Invalid powerup_type: {powerup_type_str}")

        position = data.get("position")
        if not (isinstance(position, (list, tuple)) and len(position) == 2 and
                all(isinstance(coord, int) for coord in position)):
            raise ValueError("Invalid or missing 'position' in data. Must be a list or tuple of two integers.")

        duration = data.get("duration", 0.0)
        if not isinstance(duration, (int, float)) or duration < 0:
            raise ValueError("Invalid 'duration' in data. Must be a non-negative number.")

        return cls(
            powerup_type=powerup_type,
            position=tuple(position),
            duration=duration
        )