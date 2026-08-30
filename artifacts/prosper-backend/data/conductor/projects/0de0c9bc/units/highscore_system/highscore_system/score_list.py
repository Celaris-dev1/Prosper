"""Score list management functions."""

from datetime import datetime
from typing import List, Dict, Any, Tuple

from .constants import MAX_SCORES, DATE_FORMAT
from .validation import sanitize_score_entry


def sort_scores(scores: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort scores descending by score, then ascending by date."""
    return sorted(
        scores,
        key=lambda e: (-e["score"], e["date"])
    )


def trim_scores(scores: List[Dict[str, Any]], max_scores: int = MAX_SCORES) -> List[Dict[str, Any]]:
    """Return the top max_scores entries."""
    return sort_scores(scores)[:max_scores]


def qualifies(score: int, scores: List[Dict[str, Any]]) -> bool:
    """Return True if a new score would make the top list."""
    if score <= 0:
        return False
    if len(scores) < MAX_SCORES:
        return True
    # If list is full, score must be greater than the lowest score
    lowest = min(e["score"] for e in scores)
    return score > lowest


def add_score(score: int, snake_length: int, scores: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], bool]:
    """Add a new score entry, return (updated_scores, qualified)."""
    if not isinstance(score, int) or score < 0:
        raise ValueError("Score must be a non-negative integer")
    if not isinstance(snake_length, int) or snake_length < 0:
        raise ValueError("Snake length must be a non-negative integer")

    entry = {
        "score": score,
        "date": datetime.utcnow().strftime(DATE_FORMAT),
        "snake_length": snake_length,
    }
    # Validate entry
    entry = sanitize_score_entry(entry)

    qualified = qualifies(score, scores)
    new_scores = scores + [entry]
    new_scores = trim_scores(new_scores)
    return new_scores, qualified