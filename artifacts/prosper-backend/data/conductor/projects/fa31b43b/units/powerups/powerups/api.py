"""FastAPI router for powerup endpoints."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from .models import PowerUp, PowerUpState, PowerUpType
from .services import PowerUpService

router = APIRouter(prefix="/powerups", tags=["powerups"])

# Shared service instance (in a real app, this would be dependency-injected)
_service = PowerUpService()


# Pydantic request/response models
class SpawnRequest(BaseModel):
    type: PowerUpType
    x: int = Field(..., ge=0, description="X coordinate (non-negative)")
    y: int = Field(..., ge=0, description="Y coordinate (non-negative)")
    duration: Optional[float] = Field(
        None, gt=0, description="Effect duration in seconds (positive)"
    )


class ApplyRequest(BaseModel):
    powerup_id: str = Field(..., min_length=1, description="Powerup ID")


class ExpireRequest(BaseModel):
    powerup_id: str = Field(..., min_length=1, description="Powerup ID")


@router.get("", response_model=List[PowerUp])
def list_powerups(
    state: Optional[PowerUpState] = Query(None, description="Filter by state"),
) -> List[PowerUp]:
    """List powerups, optionally filtered by state."""
    all_powerups = list(_service._powerups.values())
    if state:
        return [p for p in all_powerups if p.state == state]
    return all_powerups


@router.post("/spawn", response_model=PowerUp, status_code=status.HTTP_201_CREATED)
def spawn_powerup(request: SpawnRequest) -> PowerUp:
    """Spawn a new powerup."""
    return _service.spawn(
        type=request.type,
        x=request.x,
        y=request.y,
        duration=request.duration,
    )


@router.post("/apply", response_model=PowerUp)
def apply_powerup(request: ApplyRequest) -> PowerUp:
    """Apply (consume) a powerup."""
    try:
        return _service.apply(request.powerup_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/expire", response_model=PowerUp)
def expire_powerup(request: ExpireRequest) -> PowerUp:
    """Expire a powerup (e.g., effect duration ended)."""
    try:
        return _service.expire(request.powerup_id)
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/cleanup", response_model=int)
def cleanup_expired() -> int:
    """Expire all powerups whose duration has passed."""
    return _service.cleanup_expired()