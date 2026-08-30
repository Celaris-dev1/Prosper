"""Scoring utilities for Snake Eater Arcade Deck.

Provides functions to calculate and manage scores, including high-score
tracking (in-memory for now; persistence handled by another unit).
"""

from __future__ import annotations

from .models import GameConfig, GameState, PowerUpType


class Scoring:
    """Static scoring helpers."""

    @staticmethod
    def food_points(config: GameConfig) -> int:
        """Return points awarded for eating food."""
        return config.food_points

    @staticmethod
    def powerup_points(config: GameConfig) -> int:
        """Return points awarded for collecting a power-up."""
        return config.powerup_points

    @staticmethod
    def level_bonus(config: GameConfig) -> int:
        """Return bonus points for advancing a level."""
        return config.level_bonus

    @staticmethod
    def calculate_score(state: GameState, config: GameConfig) -> int:
        """Calculate the current score based on game state.

        This is a convenience method; the engine already updates the score
        incrementally, but this can be used for validation or display.

        Args:
            state: Current game state.
            config: Game configuration.

        Returns:
            The current score.
        """
        return state.score

    @staticmethod
    def high_score() -> int:
        """Return the in-memory high score.

        Note: This is a placeholder; persistence is handled by another unit.
        """
        # In a real implementation this would read from a store.
        return 0

    @staticmethod
    def update_high_score(score: int) -> int:
        """Update the high score if the given score is higher.

        Args:
            score: New score to compare.

        Returns:
            The updated high score.
        """
        # Placeholder: no persistence.
        return max(Scoring.high_score(), score)