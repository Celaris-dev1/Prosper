"""ELO rating calculation utilities."""
import math


def expected_score(rating_a: float, rating_b: float) -> float:
    """
    Calculate the expected score (probability of winning) for player A against player B.
    Uses the standard ELO formula.
    """
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400.0))


def update_rating(rating: float, expected: float, actual: float, k: float = 32.0) -> float:
    """
    Update a player's rating after a match.
    rating: current rating
    expected: expected score (0-1)
    actual: actual score (1 for win, 0 for loss, 0.5 for draw)
    k: K-factor (default 32)
    Returns the new rating.
    """
    return rating + k * (actual - expected)