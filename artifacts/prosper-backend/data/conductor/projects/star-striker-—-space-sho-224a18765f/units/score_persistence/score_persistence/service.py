from typing import List, Optional

from .models import ScoreEntry
from .storage import ScoreStorage


class ScoreService:
    def __init__(self, storage: Optional[ScoreStorage] = None):
        self.storage = storage or ScoreStorage()

    def submit_score(self, player_name: str, score: int, level: int = 1) -> ScoreEntry:
        entry = ScoreEntry(player_name=player_name, score=score, level=level)
        self.storage.add_score(entry)
        return entry

    def get_leaderboard(self, limit: int = 10) -> List[ScoreEntry]:
        return self.storage.get_top_scores(limit)

    def get_player_best(self, player_name: str) -> Optional[ScoreEntry]:
        return self.storage.get_player_best(player_name)

    def get_player_history(self, player_name: str, limit: int = 10) -> List[ScoreEntry]:
        return self.storage.get_player_scores(player_name, limit)