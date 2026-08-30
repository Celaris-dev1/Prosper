"""Data models for the Levels Progression service."""
from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any
from enum import Enum


class PowerUpType(str, Enum):
    """Types of power-ups that can appear on a level."""
    SLOW = "slow"      # Reduces snake speed temporarily
    SHIELD = "shield"  # Protects snake from one collision
    GROW = "grow"      # Increases snake length (challenge)


class LevelConfig(BaseModel):
    """Configuration for a single level."""
    level: int = Field(ge=1, description="Level number")
    speed: float = Field(gt=0, description="Snake speed in tiles per second")
    grid_width: int = Field(ge=10, le=100, description="Grid width in tiles")
    grid_height: int = Field(ge=10, le=100, description="Grid height in tiles")
    obstacles: List[tuple[int, int]] = Field(
        default_factory=list,
        description="List of (x, y) obstacle coordinates",
    )
    power_ups: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="List of power-up placements: {'position': (x, y), 'type': PowerUpType}",
    )
    food_count: int = Field(ge=1, le=10, description="Number of food items on the level")

    @field_validator("obstacles")
    @classmethod
    def validate_obstacles(cls, v):
        for pos in v:
            if len(pos) != 2:
                raise ValueError("Obstacle must be a tuple of (x, y)")
        return v

    @field_validator("power_ups")
    @classmethod
    def validate_power_ups(cls, v):
        for pu in v:
            if "position" not in pu or "type" not in pu:
                raise ValueError("Power-up must have 'position' and 'type'")
            if len(pu["position"]) != 2:
                raise ValueError("Power-up position must be (x, y)")
            if pu["type"] not in PowerUpType.__members__.values():
                raise ValueError(f"Invalid power-up type: {pu['type']}")
        return v


class LevelDefinition(BaseModel):
    """Metadata for a level (used for listing)."""
    level: int
    name: str
    description: str


class PlayerProgress(BaseModel):
    """Persistent progress for a player."""
    player_id: str = Field(..., min_length=1, max_length=64)
    current_level: int = Field(default=1, ge=1)
    highest_level: int = Field(default=1, ge=1)
    score: int = Field(default=0, ge=0)
    completed_levels: List[int] = Field(default_factory=list)
    last_updated: Optional[str] = None


class ProgressUpdate(BaseModel):
    """Request body for updating player progress."""
    player_id: str = Field(..., min_length=1, max_length=64)
    level_completed: int = Field(ge=1, description="Level number just completed")
    score_earned: int = Field(ge=0, description="Score earned on that level")
    new_level: Optional[int] = Field(
        default=None,
        ge=1,
        description="Next level to play (if different from current)",
    )