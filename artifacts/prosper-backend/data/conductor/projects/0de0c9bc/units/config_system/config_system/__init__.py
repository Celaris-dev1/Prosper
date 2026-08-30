"""
Config System public API.
Re-exports the Config class and validation/utility functions.
"""

from .constants import Config
from .validate import (
    validate_grid_size,
    validate_tile_size,
    validate_move_speed,
    validate_colors,
    validate_rules,
)
from .utils import parse_color, clamp

__all__ = [
    "Config",
    "validate_grid_size",
    "validate_tile_size",
    "validate_move_speed",
    "validate_colors",
    "validate_rules",
    "parse_color",
    "clamp",
]