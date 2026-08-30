from typing import List

from .models import ScoreCreate, ScoreEntry
from .storage import ScoreStorage


class ScoreService:
    def __init__(self, storage: ScoreStorage):
        self.storage = storage

    def submit_score(self, score: ScoreCreate) -> ScoreEntry:
        # Additional business validation can be added here if needed
        return self.storage.add_score(score)

    def get_leaderboard(self, limit: int = 10) -> List[ScoreEntry]:
        if limit < 1:
            raise ValueError("limit must be a positive integer")
        return self.storage.get_top_scores(limit)

    def get_all_scores(self) -> List[ScoreEntry]:
        return self.storage.get_all_scores()

    def clear_scores(self) -> None:
        self.storage.clear_scores()