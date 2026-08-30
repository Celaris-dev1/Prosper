"""FastAPI endpoints for the scoreboard service."""
from typing import Optional

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from pydantic import ValidationError

from .models import ScoreEntry, ScoreboardResponse
from .services import ScoreboardService, ScoreboardStorageError

router = APIRouter(prefix="/scores", tags=["scoreboard"])


def get_service() -> ScoreboardService:
    """Dependency that returns a singleton service instance."""
    # In production, this could be wired via a container.
    if not hasattr(get_service, "_service"):
        get_service._service = ScoreboardService()
    return get_service._service


@router.post(
    "",
    response_model=ScoreEntry,
    status_code=status.HTTP_201_CREATED,
    summary="Submit a new score",
)
def submit_score(
    entry: ScoreEntry,
    service: ScoreboardService = Depends(get_service),
) -> ScoreEntry:
    """Add a score entry to the leaderboard."""
    try:
        return service.add_score(entry)
    except ScoreboardStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not store score",
        ) from exc


@router.get(
    "/top",
    response_model=ScoreboardResponse,
    summary="Get top scores",
)
def get_top_scores(
    limit: int = Query(10, ge=1, le=100),
    service: ScoreboardService = Depends(get_service),
) -> ScoreboardResponse:
    """Return the highest scores."""
    try:
        scores = service.get_top_scores(limit)
    except ScoreboardStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read scoreboard",
        ) from exc
    return ScoreboardResponse(scores=scores, total=len(scores), limit=limit)


@router.get(
    "/player/{player_name}",
    response_model=Optional[ScoreEntry],
    summary="Get a player's best score",
)
def get_player_best(
    player_name: str,
    service: ScoreboardService = Depends(get_service),
) -> Optional[ScoreEntry]:
    """Return the best score for a player, or 404 if none."""
    try:
        best = service.get_player_best(player_name)
    except ScoreboardStorageError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Could not read scoreboard",
        ) from exc
    if best is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found",
        )
    return best


def create_app() -> FastAPI:
    """Create the FastAPI application with the scoreboard router."""
    app = FastAPI(title="Snake Eater Scoreboard", version="1.0.0")
    app.include_router(router)
    return app