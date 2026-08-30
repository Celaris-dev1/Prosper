"""Score tracking for the game."""
from dataclasses import dataclass


@dataclass
class Score:
    """Tracks the player's score.

    Attributes:
        value: Current score.
    """

    value: int = 0

    def add(self, points: int) -> None:
        """Add points to the score."""
        self.value += points

    def reset(self) -> None:
        """Reset score to zero."""
        self.value = 0