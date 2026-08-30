"""FastAPI router for score persistence endpoints."""

from fastapi import APIRouter, HTTPException, Query, status

from .models import ScoreEntry, ScoreResponse, TopScoresResponse
from .services import ScoreService

router = APIRouter(prefix="/scores", tags=["scores"])

# Singleton service instance (in a real app this would be dependency-injected)
_service = ScoreService()


@router.post(
    "",
    response_model=ScoreResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_score(entry: ScoreEntry) -> ScoreResponse:
    """Submit a new score."""
    return _service.add_score(entry)


@router.get(
    "/top",
    response_model=TopScoresResponse,
)
async def get_top_scores(
    limit: int = Query(default=10, ge=1, le=100),
) -> TopScoresResponse:
    """Get the top scores."""
    scores = _service.get_top_scores(limit)
    return TopScoresResponse(scores=scores)


@router.get(
    "/player/{player_name}",
    response_model=ScoreResponse,
)
async def get_player_best(player_name: str) -> ScoreResponse:
    """Get the best score for a specific player."""
    best = _service.get_player_best_score(player_name)
    if best is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Player not found",
        )
    return best