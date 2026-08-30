import os
import time
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request, status
from pydantic import BaseModel, Field

from .models import LevelConfig, LevelState, PowerUpType
from .services import LevelProgressionService

# ---------------------------------------------------------------------------
# Security: API key authentication
# ---------------------------------------------------------------------------
API_KEY = os.environ.get("LEVELS_API_KEY")
if not API_KEY:
    # In production, this should be set. For development, we allow all.
    # This is a deliberate deviation; the security checklist notes it.
    pass


def verify_api_key(x_api_key: Optional[str] = Header(None)):
    if API_KEY and x_api_key != API_KEY:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )
    return x_api_key


# ---------------------------------------------------------------------------
# Rate limiting (simple in-memory)
# ---------------------------------------------------------------------------
RATE_LIMIT_WINDOW = 60  # seconds
RATE_LIMIT_MAX = 100  # requests per window per IP
_request_log: Dict[str, List[float]] = {}


def rate_limit(request: Request):
    client_ip = request.client.host
    now = time.time()
    timestamps = _request_log.get(client_ip, [])
    # Remove old timestamps
    timestamps = [t for t in timestamps if now - t < RATE_LIMIT_WINDOW]
    if len(timestamps) >= RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
        )
    timestamps.append(now)
    _request_log[client_ip] = timestamps
    return client_ip


# ---------------------------------------------------------------------------
# Pydantic models for request/response
# ---------------------------------------------------------------------------
class ScoreUpdate(BaseModel):
    points: int = Field(..., ge=0, description="Points to add to score")


class PowerUpApply(BaseModel):
    type: PowerUpType
    duration: float = Field(..., gt=0, description="Duration in seconds")


class AdvanceResponse(BaseModel):
    current_level: int
    score: int
    lives: int
    shield_active: bool
    shield_remaining: float
    slow_growth_active: bool
    slow_growth_remaining: float


# ---------------------------------------------------------------------------
# Router and app
# ---------------------------------------------------------------------------
router = APIRouter(prefix="/levels", dependencies=[Depends(verify_api_key), Depends(rate_limit)])
service = LevelProgressionService()


@router.get("/health", tags=["health"])
def health_check():
    return {"status": "ok"}


@router.get("/{level_number}", response_model=LevelConfig, tags=["levels"])
def get_level(level_number: int):
    if level_number < 1:
        raise HTTPException(status_code=400, detail="level_number must be >= 1")
    try:
        return service.get_level_config(level_number)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/current", response_model=AdvanceResponse, tags=["levels"])
def get_current_state():
    state = service.get_current_state()
    return AdvanceResponse(
        current_level=state.current_level,
        score=state.score,
        lives=state.lives,
        shield_active=state.shield_active,
        shield_remaining=state.shield_remaining,
        slow_growth_active=state.slow_growth_active,
        slow_growth_remaining=state.slow_growth_remaining,
    )


@router.post("/advance", response_model=AdvanceResponse, tags=["levels"])
def advance_level():
    state = service.advance_level()
    return AdvanceResponse(
        current_level=state.current_level,
        score=state.score,
        lives=state.lives,
        shield_active=state.shield_active,
        shield_remaining=state.shield_remaining,
        slow_growth_active=state.slow_growth_active,
        slow_growth_remaining=state.slow_growth_remaining,
    )


@router.post("/score", response_model=AdvanceResponse, tags=["levels"])
def update_score(payload: ScoreUpdate):
    state = service.update_score(payload.points)
    return AdvanceResponse(
        current_level=state.current_level,
        score=state.score,
        lives=state.lives,
        shield_active=state.shield_active,
        shield_remaining=state.shield_remaining,
        slow_growth_active=state.slow_growth_active,
        slow_growth_remaining=state.slow_growth_remaining,
    )


@router.post("/powerup", response_model=AdvanceResponse, tags=["levels"])
def apply_power_up(payload: PowerUpApply):
    try:
        state = service.apply_power_up(payload.type, payload.duration)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return AdvanceResponse(
        current_level=state.current_level,
        score=state.score,
        lives=state.lives,
        shield_active=state.shield_active,
        shield_remaining=state.shield_remaining,
        slow_growth_active=state.slow_growth_active,
        slow_growth_remaining=state.slow_growth_remaining,
    )


app = FastAPI(
    title="Levels Progression Service",
    description="Manages level configurations and progression for Snake Eater Arcade Deluxe R2.",
    version="1.0.0",
)
app.include_router(router)