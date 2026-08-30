"""
Validation functions for configuration values.
Each function raises TypeError or ValueError if the input is invalid.
"""

from .utils import parse_color


def validate_grid_size(width: int, height: int) -> None:
    """Validate grid dimensions are positive integers within a sane range."""
    if not isinstance(width, int) or not isinstance(height, int):
        raise TypeError("Grid dimensions must be integers")
    if width <= 0 or height <= 0:
        raise ValueError("Grid dimensions must be positive")
    if width > 100 or height > 100:
        raise ValueError("Grid dimensions too large (max 100)")


def validate_tile_size(tile_size: int) -> None:
    """Validate tile size is an integer between 8 and 128 pixels."""
    if not isinstance(tile_size, int):
        raise TypeError("Tile size must be an integer")
    if tile_size < 8 or tile_size > 128:
        raise ValueError("Tile size must be between 8 and 128")


def validate_move_speed(move_speed: float) -> None:
    """Validate move speed is a positive number not exceeding 1.0."""
    if not isinstance(move_speed, (int, float)):
        raise TypeError("Move speed must be a number")
    if move_speed <= 0:
        raise ValueError("Move speed must be positive")
    if move_speed > 1.0:
        raise ValueError("Move speed too large (max 1.0)")


def validate_colors(colors: dict) -> None:
    """Validate the colors dict has all required keys and valid color values."""
    if not isinstance(colors, dict):
        raise TypeError("Colors must be a dict")
    required_keys = {"background", "snake", "food", "wall", "score"}
    missing = required_keys - set(colors.keys())
    if missing:
        raise ValueError(f"Missing color keys: {missing}")
    for key, value in colors.items():
        parse_color(value)  # raises if invalid


def validate_rules(rules: dict) -> None:
    """Validate the rules dict has all required keys and sensible values."""
    if not isinstance(rules, dict):
        raise TypeError("Rules must be a dict")
    required_keys = {
        "max_length",
        "score_per_food",
        "initial_length",
        "speed_increase_per_food",
        "max_speed",
        "min_speed",
    }
    missing = required_keys - set(rules.keys())
    if missing:
        raise ValueError(f"Missing rule keys: {missing}")

    if rules["max_length"] <= 0:
        raise ValueError("max_length must be positive")
    if rules["score_per_food"] <= 0:
        raise ValueError("score_per_food must be positive")
    if rules["initial_length"] <= 0:
        raise ValueError("initial_length must be positive")
    if rules["speed_increase_per_food"] < 0:
        raise ValueError("speed_increase_per_food cannot be negative")
    if rules["max_speed"] <= 0 or rules["min_speed"] <= 0:
        raise ValueError("max_speed and min_speed must be positive")
    if rules["max_speed"] > rules["min_speed"]:
        raise ValueError("max_speed must be <= min_speed")