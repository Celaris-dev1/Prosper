"""Score tracking with validation and overflow protection."""
from __future__ import annotations

from typing import Optional

MAX_SCORE = 1_000_000_000  # 1e9


class Score:
    """Tracks the player's score with monotonic increase validation."""

    def __init__(self, initial_score: int = 0) -> None:
        if not isinstance(initial_score, int):
            raise TypeError("initial_score must be an integer")
        if initial_score < 0:
            raise ValueError("initial_score cannot be negative")
        self._score = min(initial_score, MAX_SCORE)

    @property
    def score(self) -> int:
        """Current score."""
        return self._score

    def add_score(self, points: int) -> bool:
        """
        Add points to the score.

        Returns True if the addition was accepted, False if rejected.
        Rejection occurs if points is not a positive integer or if the
        resulting score would exceed MAX_SCORE (in which case it is capped).
        """
        if not isinstance(points, int):
            return False
        if points <= 0:
            return False
        new_score = self._score + points
        if new_score > MAX_SCORE:
            self._score = MAX_SCORE
        else:
            self._score = new_score
        return True

    def reset(self) -> None:
        """Reset score to zero."""
        self._score = 0

    def __repr__(self) -> str:
        return f"Score({self._score})"