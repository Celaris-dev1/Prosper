from __future__ import annotations
from dataclasses import dataclass


@dataclass
class Scoring:
    score: int = 0
    lives: int = 20
    kills: int = 0
    wave_number: int = 0

    def add_score(self, amount: int) -> None:
        """Add points to score."""
        if amount < 0:
            raise ValueError("Score increment cannot be negative")
        self.score += amount

    def lose_life(self, amount: int = 1) -> bool:
        """Lose lives, return True if game over (lives <= 0)."""
        if amount < 0:
            raise ValueError("Life loss cannot be negative")
        self.lives -= amount
        if self.lives < 0:
            self.lives = 0
        return self.lives <= 0

    def add_kill(self) -> None:
        """Increment kill counter."""
        self.kills += 1

    def next_wave(self) -> None:
        """Advance wave counter."""
        self.wave_number += 1

    def is_game_over(self) -> bool:
        return self.lives <= 0