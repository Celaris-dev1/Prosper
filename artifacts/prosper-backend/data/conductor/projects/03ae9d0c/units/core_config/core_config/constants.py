"""
Central configuration constants for Snake Eater Reborn.
Validates all values at import time and on runtime mutation.
"""

from typing import Any, Dict

# Default values
_DEFAULTS = {
    "GRID_SIZE": 20,
    "SNAKE_SPEED": 5.0,
    "GROWTH_RATE": 1,
    "COLORS": {
        "background": "#000000",
        "snake": "#00ff00",
        "food": "#ff0000",
        "text": "#ffffff",
    },
}

# Validated constants (set after validation)
GRID_SIZE: int = None
SNAKE_SPEED: float = None
GROWTH_RATE: int = None
COLORS: Dict[str, str] = None


def _validate_positive_int(value: Any, name: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise ValueError(f"{name} must be an integer, got {type(value).__name__}")
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def _validate_positive_float(value: Any, name: str) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool):
        raise ValueError(f"{name} must be a number, got {type(value).__name__}")
    value = float(value)
    if value <= 0:
        raise ValueError(f"{name} must be positive, got {value}")
    return value


def _validate_colors(value: Any) -> Dict[str, str]:
    if not isinstance(value, dict):
        raise ValueError(f"COLORS must be a dict, got {type(value).__name__}")
    for key, color in value.items():
        if not isinstance(key, str) or not key:
            raise ValueError("COLORS keys must be non-empty strings")
        if not isinstance(color, str) or not color:
            raise ValueError(f"COLORS['{key}'] must be a non-empty string")
    return value


def validate_config() -> None:
    """Validate all configuration constants and set module-level values."""
    global GRID_SIZE, SNAKE_SPEED, GROWTH_RATE, COLORS
    GRID_SIZE = _validate_positive_int(_DEFAULTS["GRID_SIZE"], "GRID_SIZE")
    SNAKE_SPEED = _validate_positive_float(_DEFAULTS["SNAKE_SPEED"], "SNAKE_SPEED")
    GROWTH_RATE = _validate_positive_int(_DEFAULTS["GROWTH_RATE"], "GROWTH_RATE")
    COLORS = _validate_colors(_DEFAULTS["COLORS"])


def update_config(**kwargs: Any) -> None:
    """Update configuration constants with validation."""
    global GRID_SIZE, SNAKE_SPEED, GROWTH_RATE, COLORS
    if "GRID_SIZE" in kwargs:
        GRID_SIZE = _validate_positive_int(kwargs["GRID_SIZE"], "GRID_SIZE")
    if "SNAKE_SPEED" in kwargs:
        SNAKE_SPEED = _validate_positive_float(kwargs["SNAKE_SPEED"], "SNAKE_SPEED")
    if "GROWTH_RATE" in kwargs:
        GROWTH_RATE = _validate_positive_int(kwargs["GROWTH_RATE"], "GROWTH_RATE")
    if "COLORS" in kwargs:
        COLORS = _validate_colors(kwargs["COLORS"])


def get_config() -> Dict[str, Any]:
    """Return a copy of the current configuration."""
    return {
        "GRID_SIZE": GRID_SIZE,
        "SNAKE_SPEED": SNAKE_SPEED,
        "GROWTH_RATE": GROWTH_RATE,
        "COLORS": COLORS.copy(),
    }


# Run validation at import time
validate_config()