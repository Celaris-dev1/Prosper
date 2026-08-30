"""Configuration validation and normalization."""

from .constants import DEFAULT_CONFIG, VALID_RANGES


class ConfigError(Exception):
    """Raised when a config value is invalid."""


def validate_config(config):
    """
    Validate and normalize a config dict.
    Returns a new dict with normalized values.
    Raises ConfigError for invalid types or out-of-range values.
    """
    if not isinstance(config, dict):
        raise ConfigError("Config must be a dict")

    normalized = {}
    for key, default in DEFAULT_CONFIG.items():
        if key not in config:
            normalized[key] = default
            continue
        value = config[key]

        # Boolean handling for wall_collision
        if key == "wall_collision":
            if not isinstance(value, bool):
                raise ConfigError(f"Config key '{key}' must be a boolean")
            normalized[key] = value
            continue

        # Numeric keys
        if not isinstance(value, (int, float)):
            raise ConfigError(f"Config key '{key}' must be a number, got {type(value).__name__}")

        # Range check
        min_val, max_val = VALID_RANGES[key]
        if value < min_val or value > max_val:
            raise ConfigError(f"Config key '{key}' value {value} out of range [{min_val}, {max_val}]")

        # Normalize integer fields
        if key in ("grid_size", "food_spawn_count", "level_duration_s"):
            value = int(value)

        normalized[key] = value

    return normalized


def normalize_duplicate_food_spawn(config):
    """
    Normalize duplicate food spawn attempts: if food_spawn_count > 1,
    ensure it's within max allowed (e.g., 100). Already handled by range.
    This function is a placeholder for future logic.
    """
    return config