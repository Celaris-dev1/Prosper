"""Highscore system package.

Exposes the public API for managing persistent high scores.
"""

from .index import add_score, clear_highscores, get_highscores
from .score_list import ScoreList
from .storage import Storage
from .validation import is_valid_score, validate_score_data

__all__ = [
    "add_score",
    "clear_highscores",
    "get_highscores",
    "ScoreList",
    "Storage",
    "is_valid_score",
    "validate_score_data",
]