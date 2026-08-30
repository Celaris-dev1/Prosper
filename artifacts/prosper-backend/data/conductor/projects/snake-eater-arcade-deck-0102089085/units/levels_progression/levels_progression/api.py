"""FastAPI router for levels progression endpoints."""

from typing import List

from fastapi import APIRouter, HTTPException, Query

from .models import LevelConfig, LevelProgression
from .services import get_level_config, get_all_level_configs, MAX_LEVEL

router = APIRouter(prefix="/levels", tags=["levels"])


@router.get("", response_model=List[LevelConfig])
async def list_levels(
    limit: int = Query(MAX_LEVEL, ge=1, le=MAX_LEVEL, description="Maximum number of levels to return"),
) -> List[LevelConfig]:
    """Return a list of level configurations, up to the given limit."""
    configs = get_all_level_configs()
    return configs[:limit]


@router.get("/{level_number}", response_model=LevelConfig)
async def get_level(level_number: int) -> LevelConfig:
    """Return the configuration for a specific level."""
    try:
        return get_level_config(level_number)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/progression/advance", response_model=LevelProgression)
async def advance_level(progression: LevelProgression) -> LevelProgression:
    """Advance the player to the next level if the current level is complete."""
    try:
        config = get_level_config(progression.current_level)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

    progression.advance(config)
    return progression