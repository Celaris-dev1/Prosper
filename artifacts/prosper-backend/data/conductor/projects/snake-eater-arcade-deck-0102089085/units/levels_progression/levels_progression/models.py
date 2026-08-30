"""Data models for levels progression."""

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class PowerUpType(str, Enum):
    """Types of power-ups available in the game."""

    SLOW = "slow"          # slows the snake temporarily
    SHIELD = "shield"      # protects from one collision
    GROW = "grow"          # grows the snake (penalty)
    SPEED = "speed"        # temporary speed boost


class LevelConfig(BaseModel):
    """Configuration for a single game level."""

    level_number: int = Field(ge=1, description="1-based level number")
    snake_speed: float = Field(gt=0, description="Base snake speed in cells per second")
    obstacle_count: int = Field(ge=0, description="Number of maze obstacles")
    powerup_spawn_rate: float = Field(ge=0.0, le=1.0, description="Probability of power-up spawn per tick")
    powerup_types: List[PowerUpType] = Field(
        default_factory=lambda: [PowerUpType.SLOW, PowerUpType.SHIELD],
        description="Allowed power-up types for this level",
    )
    score_to_advance: int = Field(ge=1, description="Score required to complete the level")

    @field_validator("powerup_types")
    @classmethod
    def validate_powerup_types(cls, v: List[PowerUpType]) -> List[PowerUpType]:
        """Ensure at least one power-up type is present."""
        if not v:
            raise ValueError("At least one power-up type must be specified")
        return v


class LevelProgression(BaseModel):
    """Represents the progression state for a player."""

    current_level: int = Field(ge=1, default=1)
    score: int = Field(ge=0, default=0)
    completed_levels: List[int] = Field(default_factory=list, description="Levels already completed")

    def level_complete(self, level_config: LevelConfig) -> bool:
        """Check if the current score meets the level's advancement threshold."""
        return self.score >= level_config.score_to_advance

    def advance(self, level_config: LevelConfig) -> bool:
        """Advance to the next level if the current one is complete."""
        if self.level_complete(level_config):
            if self.current_level not in self.completed_levels:
                self.completed_levels.append(self.current_level)
            self.current_level += 1
            self.score = 0  # reset score for new level
            return True
        return False