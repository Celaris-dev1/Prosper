"""FastAPI endpoints for score persistence."""
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Query, status

from .models import Score, ScoreCreate, ScoreUpdate
from .services import (
    create_score,
    delete_score,
    get_score,
    list_scores,
    update_score,
)

app = FastAPI(title="Score Persistence Service", version="1.0.0")


@app.post(
    "/scores",
    response_model=Score,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new score",
)
def create_new_score(score: ScoreCreate) -> Score:
    """Create a new score entry."""
    return create_score(score)


@app.get(
    "/scores",
    response_model=List[Score],
    summary="List scores",
)
def get_scores(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
) -> List[Score]:
    """List scores, ordered by score descending, with pagination."""
    return list_scores(limit=limit, offset=offset)


@app.get(
    "/scores/{score_id}",
    response_model=Score,
    summary="Get a score by ID",
)
def get_single_score(score_id: int) -> Score:
    """Retrieve a single score by its ID."""
    score = get_score(score_id)
    if not score:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Score with id {score_id} not found",
        )
    return score


@app.put(
    "/scores/{score_id}",
    response_model=Score,
    summary="Update a score",
)
def update_existing_score(score_id: int, score_update: ScoreUpdate) -> Score:
    """Update an existing score."""
    updated = update_score(score_id, score_update)
    if not updated:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Score with id {score_id} not found",
        )
    return updated


@app.delete(
    "/scores/{score_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a score",
)
def delete_existing_score(score_id: int) -> None:
    """Delete a score by ID."""
    deleted = delete_score(score_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Score with id {score_id} not found",
        )
    return None