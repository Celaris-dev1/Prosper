"""
Core configuration and utilities for Snake Eater Reborn.
"""

from .constants import (
    GRID_SIZE,
    SNAKE_SPEED,
    GROWTH_RATE,
    COLORS,
    validate_config,
    update_config,
    get_config,
)
from .event_bus import EventBus, event_bus
from .utils import random_int, random_position, distance, clamp

__all__ = [
    "GRID_SIZE",
    "SNAKE_SPEED",
    "GROWTH_RATE",
    "COLORS",
    "validate_config",
    "update_config",
    "get_config",
    "EventBus",
    "event_bus",
    "random_int",
    "random_position",
    "distance",
    "clamp",
]