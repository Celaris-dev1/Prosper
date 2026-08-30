from enum import Enum

class PowerupType(Enum):
    """
    Defines the types of power-ups available in the game.
    """
    SLOW = "slow"      # Slows down the snake's movement speed
    SHIELD = "shield"  # Grants temporary invulnerability
    GROW = "grow"      # Instantly increases the snake's length
    SPEED = "speed"    # Increases the snake's movement speed (opposite of SLOW)

    def __str__(self):
        return self.value

    def __repr__(self):
        return f"<PowerupType.{self.name}>"