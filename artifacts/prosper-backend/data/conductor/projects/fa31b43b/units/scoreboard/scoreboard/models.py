"""Data models for the scoreboard service."""
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class ScoreEntry(BaseModel):
    """A single score submission."""
    player_name: str = Field(..., min_length=1, max_length=32)
    score: int = Field(..., ge=0)
    level: int = Field(..., ge=1)
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    @field_validator("player_name")
    @classmethod
    def validate_player_name(cls, v: str) -> str:
        """Strip and reject names with control characters."""
        v = v.strip()
        if not v:
            raise ValueError("Player name cannot be empty")
        if any(ord(c) < 32 for c in v):
            raise ValueError("Player name contains control characters")
        return v


class ScoreboardResponse(BaseModel):
    """Response wrapper for score queries."""
    scores: List[ScoreEntry]
    total: int
    limit: Optional[int] = None