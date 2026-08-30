"""FastAPI application for the Levels Progression service."""
from fastapi import FastAPI, HTTPException, Path, Query
from typing import List, Optional
from .models import LevelConfig, PlayerProgress, ProgressUpdate, LevelDefinition
from .services import (
    get_level_config,
    list_levels,
    update_progress,
    get_progress,
    generate_level_config,
)

app = FastAPI(
    title="Levels Progression API",
    description="Service for managing snake game level progression.",
    version="1.0.0",
)


@app.get("/levels", response_model=List[LevelDefinition], tags=["levels"])
async def get_levels():
    """List all available levels."""
    return list_levels()


@app.get("/levels/{level_id}", response_model=LevelConfig, tags=["levels"])
async def get_level(
    level_id: int = Path(..., ge=1, le=50, description="Level number"),
):
    """Get configuration for a specific level."""
    try:
        return get_level_config(level_id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/progress", response_model=PlayerProgress, tags=["progress"])
async def post_progress(update: ProgressUpdate):
    """Update player progress after completing a level."""
    return update_progress(update)


@app.get("/progress/{player_id}", response_model=PlayerProgress, tags=["progress"])
async def get_player_progress(
    player_id: str = Path(..., min_length=1, max_length=64, description="Player ID"),
):
    """Get progress for a specific player."""
    progress = get_progress(player_id)
    if progress is None:
        raise HTTPException(status_code=404, detail="Player not found")
    return progress