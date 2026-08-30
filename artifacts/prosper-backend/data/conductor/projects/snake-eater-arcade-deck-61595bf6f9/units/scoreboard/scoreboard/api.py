"""FastAPI router for the scoreboard service."""
from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status

from .models import ScoreCreate, ScoreResponse
from .services import ScoreboardService

router = APIRouter(prefix="/scores", tags=["scoreboard"])

# Simple in-memory rate limiter: IP -> list of request timestamps (unix seconds)
_rate_limit_store: dict[str, list[float]] = {}
RATE_LIMIT_MAX = 10
RATE_LIMIT_WINDOW_SECONDS = 60


def rate_limit_dependency(request: Request) -> None:
    """Enforce a simple per-IP rate limit."""
    client_ip = request.client.host if request.client else "unknown"
    now = __import__("time").time()
    timestamps = _rate_limit_store.get(client_ip, [])
    # Keep only timestamps within the window
    timestamps = [ts for ts in timestamps if now - ts < RATE_LIMIT_WINDOW_SECONDS]
    if len(timestamps) >= RATE_LIMIT_MAX:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Try again later.",
        )
    timestamps.append(now)
    _rate_limit_store[client_ip] = timestamps


def get_service() -> ScoreboardService:
    """Dependency to provide a ScoreboardService instance."""
    return ScoreboardService()


@router.post("", response_model=ScoreResponse, status_code=status.HTTP_201_CREATED)
def create_score(
    payload: ScoreCreate,
    service: ScoreboardService = Depends(get_service),
    _: None = Depends(rate_limit_dependency),
) -> ScoreResponse:
    """Submit a new score."""
    entry = service.submit_score(payload)
    return ScoreResponse.from_entry(entry)


@router.get("", response_model=List[ScoreResponse])
def list_scores(
    limit: int = 10,
    offset: int = 0,
    service: ScoreboardService = Depends(get_service),
    _: None = Depends(rate_limit_dependency),
) -> List[ScoreResponse]:
    """List top scores with pagination."""
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    if offset < 0:
        raise HTTPException(status_code=400, detail="offset must be non-negative")
    entries = service.get_top_scores(limit=limit, offset=offset)
    return [ScoreResponse.from_entry(e) for e in entries]


@router.get("/{score_id}", response_model=ScoreResponse)
def get_score(
    score_id: int,
    service: ScoreboardService = Depends(get_service),
    _: None = Depends(rate_limit_dependency),
) -> ScoreResponse:
    """Fetch a single score by ID."""
    entry = service.get_score(score_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Score not found")
    return ScoreResponse.from_entry(entry)


@router.delete("/{score_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_score(
    score_id: int,
    service: ScoreboardService = Depends(get_service),
    _: None = Depends(rate_limit_dependency),
) -> None:
    """Delete a score by ID."""
    deleted = service.delete_score(score_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Score not found")
    return None