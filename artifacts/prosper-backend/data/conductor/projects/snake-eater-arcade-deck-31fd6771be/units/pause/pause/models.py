"""Pydantic models for the pause service."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class PauseRequest(BaseModel):
    """Request body for pausing a session (currently unused, kept for future extensions)."""

    reason: Optional[str] = Field(default=None, max_length=200)


class PauseResponse(BaseModel):
    """Response indicating the pause state of a session."""

    session_id: UUID
    paused: bool
    paused_at: Optional[datetime] = None
    resumed_at: Optional[datetime] = None


class PauseStatus(BaseModel):
    """Current pause status for a session."""

    session_id: UUID
    paused: bool
    paused_at: Optional[datetime] = None
    resumed_at: Optional[datetime] = None
    total_pause_seconds: float = 0.0