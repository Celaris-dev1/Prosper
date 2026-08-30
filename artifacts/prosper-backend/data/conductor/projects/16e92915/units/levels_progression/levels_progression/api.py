from typing import List, Optional

from .models import Level, LevelConfig, LevelProgressionResult, Obstacle
from .services import (
    get_level_by_id,
    get_next_level,
    is_level_unlocked,
    unlock_level,
    validate_progression,
)


def create_level(
    level_id: str,
    name: str,
    order: int,
    obstacles: Optional[List[Obstacle]] = None,
    required_score: int = 0,
) -> Level:
    """Create a new level."""
    return Level(
        id=level_id,
        name=name,
        order=order,
        obstacles=obstacles or [],
        required_score=required_score,
    )


def create_level_config(levels: List[Level], start_level_id: Optional[str] = None) -> LevelConfig:
    """Create a level configuration."""
    return LevelConfig(levels=levels, start_level_id=start_level_id)


def get_level(config: LevelConfig, level_id: str) -> Optional[Level]:
    """Retrieve a level by its ID."""
    return get_level_by_id(config, level_id)


def get_next_level_id(config: LevelConfig, current_level_id: str) -> Optional[str]:
    """Get the ID of the next level after the given one."""
    next_level = get_next_level(config, current_level_id)
    return next_level.id if next_level else None


def check_level_unlocked(config: LevelConfig, level_id: str) -> bool:
    """Check if a level is unlocked."""
    return is_level_unlocked(config, level_id)


def unlock_level(config: LevelConfig, level_id: str) -> bool:
    """Unlock a level."""
    return unlock_level(config, level_id)


def attempt_progression(
    config: LevelConfig,
    current_level_id: str,
    score: int,
) -> LevelProgressionResult:
    """Attempt to progress from the current level with a given score."""
    return validate_progression(config, current_level_id, score)