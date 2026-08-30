"""Data models for the scoreboard service."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator


@dataclass
class ScoreEntry:
    """Internal representation of a score record."""
    id: int
    player_name: str
    score: int
    level: int
    created_at: datetime


class ScoreCreate(BaseModel):
    """Request payload for submitting a new score."""
    player_name: str = Field(..., min_length=1, max_length=50, description="Player's display name")
    score: int = Field(..., ge=0, description="Final score")
    level: int = Field(1, ge=1, description="Level reached")

    @field_validator("player_name")
    @classmethod
    def validate_player_name(cls, v: str) -> str:
        """Strip and ensure no control characters."""
        v = v.strip()
        if not v:
            raise ValueError("Player name cannot be empty")
        if any(ord(c) < 32 for c in v):
            raise ValueError("Player name contains control characters")
        return v


class ScoreResponse(BaseModel):
    """Response payload for a score record."""
    id: int
    player_name: str
    score: int
    level: int
    created_at: datetime

    @classmethod
    def from_entry(cls, entry: ScoreEntry) -> "ScoreResponse":
        """Convert a ScoreEntry to a response model."""
        return cls(
            id=entry.id,
            player_name=entry.player_name,
            score=entry.score,
            level=entry.level,
            created_at=entry.created_at,
        )