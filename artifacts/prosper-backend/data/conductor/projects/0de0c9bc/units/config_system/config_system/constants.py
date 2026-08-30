"""
Centralized configuration constants and Config class for Snake Eater Reborn.
All game systems should import from this module to avoid magic numbers.
"""

from .validate import (
    validate_grid_size,
    validate_tile_size,
    validate_move_speed,
    validate_colors,
    validate_rules,
)


class Config:
    """
    Holds all game configuration values and validates them on instantiation.
    """

    def __init__(
        self,
        grid_width: int = 20,
        grid_height: int = 20,
        tile_size: int = 32,
        move_speed: float = 0.1,
        colors: dict = None,
        rules: dict = None,
    ):
        self.grid_width = grid_width
        self.grid_height = grid_height
        self.tile_size = tile_size
        self.move_speed = move_speed
        self.colors = colors if colors is not None else self.default_colors()
        self.rules = rules if rules is not None else self.default_rules()
        self.validate()

    @staticmethod
    def default_colors() -> dict:
        """Default color palette for the game."""
        return {
            "background": "#000000",
            "snake": "#00ff00",
            "food": "#ff0000",
            "wall": "#ffffff",
            "score": "#ffffff",
        }

    @staticmethod
    def default_rules() -> dict:
        """Default gameplay rules."""
        return {
            "max_length": 100,
            "score_per_food": 10,
            "initial_length": 3,
            "speed_increase_per_food": 0.005,
            "max_speed": 0.02,
            "min_speed": 0.2,
        }

    def validate(self) -> None:
        """Validate all configuration values, raising on invalid input."""
        validate_grid_size(self.grid_width, self.grid_height)
        validate_tile_size(self.tile_size)
        validate_move_speed(self.move_speed)
        validate_colors(self.colors)
        validate_rules(self.rules)