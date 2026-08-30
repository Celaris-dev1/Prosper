"""Pydantic models for score persistence."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class ScoreEntry(BaseModel):
    """A single score submission."""

    player_name: str = Field(..., min_length=1, max_length=50)
    score: int = Field(..., ge=0)
    level: int = Field(default=1, ge=1)
    timestamp: Optional[datetime] = None

    @field_validator("player_name")
    @classmethod
    def validate_player_name(cls, v: str) -> str:
        """Strip and ensure non-empty after stripping."""
        v = v.strip()
        if not v:
            raise ValueError("player_name must not be empty")
        return v


class ScoreResponse(BaseModel):
    """A score entry as returned by the API."""

    player_name: str
    score: int
    level: int
    timestamp: datetime


class TopScoresResponse(BaseModel):
    """List of top scores."""

    scores: list[ScoreResponse]