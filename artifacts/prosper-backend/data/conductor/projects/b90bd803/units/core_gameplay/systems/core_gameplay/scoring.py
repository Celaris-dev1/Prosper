"""Scoring management for Snake game."""


class ScoreManager:
    """Tracks and updates the player's score.

    Score increases by a fixed amount per food eaten.
    """

    def __init__(self, points_per_food: int = 10):
        if points_per_food <= 0:
            raise ValueError("points_per_food must be positive")
        self._score = 0
        self._points_per_food = points_per_food

    @property
    def score(self) -> int:
        """Current score."""
        return self._score

    def add_food_score(self) -> None:
        """Increment score when food is eaten."""
        self._score += self._points_per_food

    def reset(self) -> None:
        """Reset score to zero."""
        self._score = 0