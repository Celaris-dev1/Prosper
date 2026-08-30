"""Pydantic models for score persistence."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ScoreBase(BaseModel):
    """Base score model with common fields."""

    player_name: str = Field(..., min_length=1, max_length=50)
    score: int = Field(..., ge=0)


class ScoreCreate(ScoreBase):
    """Model for creating a new score."""

    @field_validator("player_name")
    @classmethod
    def validate_player_name(cls, v: str) -> str:
        """Ensure player name is not just whitespace."""
        if not v.strip():
            raise ValueError("Player name cannot be empty or whitespace")
        return v.strip()


class ScoreUpdate(BaseModel):
    """Model for updating an existing score."""

    player_name: Optional[str] = Field(None, min_length=1, max_length=50)
    score: Optional[int] = Field(None, ge=0)

    @field_validator("player_name")
    @classmethod
    def validate_player_name(cls, v: Optional[str]) -> Optional[str]:
        """Ensure player name is not just whitespace if provided."""
        if v is not None and not v.strip():
            raise ValueError("Player name cannot be empty or whitespace")
        return v.strip() if v else v


class Score(ScoreBase):
    """Full score model as stored in the database."""

    id: int
    created_at: datetime

    class Config:
        from_attributes = True