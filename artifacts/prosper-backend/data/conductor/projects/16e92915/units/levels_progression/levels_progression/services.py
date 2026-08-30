from typing import List, Optional

from .models import Level, LevelConfig, LevelProgressionResult


def get_level_by_id(config: LevelConfig, level_id: str) -> Optional[Level]:
    """Return the level with the given ID, or None if not found."""
    for level in config.levels:
        if level.id == level_id:
            return level
    return None


def get_next_level(config: LevelConfig, current_level_id: str) -> Optional[Level]:
    """Return the level that comes after the given one, or None if it's the last."""
    current = get_level_by_id(config, current_level_id)
    if current is None:
        return None
    # Find the level with the next order value
    next_level = None
    for level in config.levels:
        if level.order > current.order:
            if next_level is None or level.order < next_level.order:
                next_level = level
    return next_level


def is_level_unlocked(config: LevelConfig, level_id: str) -> bool:
    """Check if a level is unlocked (not locked)."""
    level = get_level_by_id(config, level_id)
    if level is None:
        return False
    return not level.is_locked


def unlock_level(config: LevelConfig, level_id: str) -> bool:
    """Unlock a level by setting is_locked to False."""
    level = get_level_by_id(config, level_id)
    if level is None:
        return False
    level.is_locked = False
    return True


def validate_progression(
    config: LevelConfig,
    current_level_id: str,
    score: int,
) -> LevelProgressionResult:
    """Check if the player can progress from the current level."""
    current = get_level_by_id(config, current_level_id)
    if current is None:
        return LevelProgressionResult(
            success=False,
            message=f"Level '{current_level_id}' not found.",
        )

    if current.is_locked:
        return LevelProgressionResult(
            success=False,
            current_level=current,
            message="Current level is locked.",
        )

    if score < current.required_score:
        return LevelProgressionResult(
            success=False,
            current_level=current,
            message=f"Score {score} is below required {current.required_score}.",
        )

    next_level = get_next_level(config, current_level_id)
    if next_level is None:
        return LevelProgressionResult(
            success=True,
            current_level=current,
            next_level=None,
            message="All levels completed.",
        )

    # Unlock the next level
    next_level.is_locked = False
    return LevelProgressionResult(
        success=True,
        current_level=current,
        next_level=next_level,
        message="Progression successful.",
    )