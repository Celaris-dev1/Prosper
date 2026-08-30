from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from .models import Score
from .database import get_db
from auth.middleware import get_current_user, require_role
from auth.rate_limit import rate_limit

router = APIRouter(prefix="/scores", tags=["scores"])

@router.post("", status_code=status.HTTP_201_CREATED)
@rate_limit(limit=60, window=60)  # 60 requests per minute
async def submit_score(
    level: str,
    score: int,
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    Submit a new score. Only the authenticated user can submit for themselves.
    """
    if score < 0:
        raise HTTPException(status_code=400, detail="Score cannot be negative")
    if not level or len(level) > 50:
        raise HTTPException(status_code=400, detail="Invalid level name")

    new_score = Score(user_id=user.id, score=score, level=level)
    db.add(new_score)
    db.commit()
    db.refresh(new_score)
    return new_score.to_dict()

@router.get("/leaderboard", response_model=List[dict])
@rate_limit(limit=120, window=60)
async def get_leaderboard(
    limit: int = 10,
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    Get top scores across all players.
    """
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="Limit must be between 1 and 100")
    scores = db.query(Score).order_by(Score.score.desc()).limit(limit).all()
    return [s.to_dict() for s in scores]

@router.get("/me", response_model=List[dict])
@rate_limit(limit=120, window=60)
async def get_my_scores(
    db: Session = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    Get all scores for the authenticated user.
    """
    scores = db.query(Score).filter(Score.user_id == user.id).order_by(Score.created_at.desc()).all()
    return [s.to_dict() for s in scores]