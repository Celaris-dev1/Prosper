"""Business logic for score persistence."""

import threading
from datetime import datetime, timezone
from typing import Optional

from .models import ScoreEntry, ScoreResponse


class ScoreService:
    """In-memory score store with thread safety.

    In a production environment this would be backed by a database,
    but for this unit we keep it simple and deterministic.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._scores: list[ScoreResponse] = []

    def add_score(self, entry: ScoreEntry) -> ScoreResponse:
        """Add a new score entry and return the stored record."""
        timestamp = entry.timestamp or datetime.now(timezone.utc)
        record = ScoreResponse(
            player_name=entry.player_name,
            score=entry.score,
            level=entry.level,
            timestamp=timestamp,
        )
        with self._lock:
            self._scores.append(record)
        return record

    def get_top_scores(self, limit: int = 10) -> list[ScoreResponse]:
        """Return the top `limit` scores sorted descending by score."""
        with self._lock:
            # Sort a copy to avoid holding the lock during sort
            sorted_scores = sorted(
                self._scores, key=lambda s: s.score, reverse=True
            )
        return sorted_scores[:limit]

    def get_player_best_score(self, player_name: str) -> Optional[ScoreResponse]:
        """Return the highest score for a given player, or None if not found."""
        with self._lock:
            player_scores = [
                s for s in self._scores if s.player_name == player_name
            ]
        if not player_scores:
            return None
        return max(player_scores, key=lambda s: s.score)