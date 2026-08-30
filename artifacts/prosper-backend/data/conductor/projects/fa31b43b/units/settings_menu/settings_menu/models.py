"""Data models for the settings menu service."""

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class DifficultyLevel(str, Enum):
    """Available difficulty levels for the game."""

    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"
    EXPERT = "expert"


class Settings(BaseModel):
    """User settings for the Snake Eater Arcade Deluxe game.

    Attributes:
        volume: Master volume (0.0 to 1.0).
        sound_enabled: Whether sound effects are enabled.
        music_enabled: Whether background music is enabled.
        difficulty: Selected difficulty level.
        show_grid: Whether to show the grid overlay.
        high_contrast: Whether to use high-contrast colors.
        player_name: Optional player name for leaderboard.
    """

    volume: float = Field(default=0.8, ge=0.0, le=1.0)
    sound_enabled: bool = True
    music_enabled: bool = True
    difficulty: DifficultyLevel = DifficultyLevel.MEDIUM
    show_grid: bool = False
    high_contrast: bool = False
    player_name: Optional[str] = Field(default=None, max_length=20)

    @field_validator("player_name")
    @classmethod
    def validate_player_name(cls, v: Optional[str]) -> Optional[str]:
        """Ensure player name is alphanumeric and trimmed."""
        if v is None:
            return v
        v = v.strip()
        if not v:
            return None
        if not v.isalnum():
            raise ValueError("Player name must be alphanumeric")
        return v

    def to_dict(self) -> dict:
        """Return a dictionary representation for storage."""
        data = self.model_dump()
        data["difficulty"] = self.difficulty.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "Settings":
        """Create a Settings instance from a dictionary."""
        if "difficulty" in data and isinstance(data["difficulty"], str):
            data["difficulty"] = DifficultyLevel(data["difficulty"])
        return cls(**data)