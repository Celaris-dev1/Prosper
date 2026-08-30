"""Data models for the pause service."""

from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field


class PauseStatus(str, Enum):
    """Current pause status of the game session."""

    RUNNING = "running"
    PAUSED = "paused"


class PauseState(BaseModel):
    """Immutable snapshot of the pause state."""

    status: PauseStatus = PauseStatus.RUNNING
    paused_at: Optional[datetime] = None
    resumed_at: Optional[datetime] = None
    pause_count: int = Field(default=0, ge=0)
    total_paused_seconds: float = Field(default=0.0, ge=0.0)