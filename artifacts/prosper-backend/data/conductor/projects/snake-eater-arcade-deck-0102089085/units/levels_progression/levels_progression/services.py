"""Business logic for level progression and configuration generation."""

from typing import List

from .models import LevelConfig, LevelProgression, PowerUpType

# Base parameters for level scaling
_BASE_SPEED = 5.0          # cells per second at level 1
_SPEED_INCREMENT = 0.5     # speed increase per level
_BASE_OBSTACLES = 0
_OBSTACLE_INCREMENT = 2
_BASE_POWERUP_RATE = 0.1
_POWERUP_RATE_INCREMENT = 0.02
_BASE_SCORE_TO_ADVANCE = 50
_SCORE_INCREMENT = 25

# Maximum level supported (arbitrary but reasonable)
MAX_LEVEL = 100


def calculate_speed(level_number: int) -> float:
    """Calculate snake speed for a given level number."""
    if level_number < 1:
        raise ValueError("Level number must be >= 1")
    return _BASE_SPEED + (level_number - 1) * _SPEED_INCREMENT


def get_level_config(level_number: int) -> LevelConfig:
    """Generate a LevelConfig for the given level number."""
    if level_number < 1 or level_number > MAX_LEVEL:
        raise ValueError(f"Level number must be between 1 and {MAX_LEVEL}")

    speed = calculate_speed(level_number)
    obstacle_count = _BASE_OBSTACLES + (level_number - 1) * _OBSTACLE_INCREMENT
    powerup_rate = min(1.0, _BASE_POWERUP_RATE + (level_number - 1) * _POWERUP_RATE_INCREMENT)
    score_to_advance = _BASE_SCORE_TO_ADVANCE + (level_number - 1) * _SCORE_INCREMENT

    # Add more power-up types as levels increase
    powerup_types = [PowerUpType.SLOW, PowerUpType.SHIELD]
    if level_number >= 3:
        powerup_types.append(PowerUpType.GROW)
    if level_number >= 5:
        powerup_types.append(PowerUpType.SPEED)

    return LevelConfig(
        level_number=level_number,
        snake_speed=speed,
        obstacle_count=obstacle_count,
        powerup_spawn_rate=powerup_rate,
        powerup_types=powerup_types,
        score_to_advance=score_to_advance,
    )


def get_all_level_configs() -> List[LevelConfig]:
    """Return configurations for all supported levels."""
    return [get_level_config(i) for i in range(1, MAX_LEVEL + 1)]


def is_level_complete(progression: LevelProgression, level_config: LevelConfig) -> bool:
    """Check if the player has met the score threshold for the current level."""
    return progression.level_complete(level_config)


def next_level_number(progression: LevelProgression) -> int:
    """Return the next level number the player should play."""
    return progression.current_level