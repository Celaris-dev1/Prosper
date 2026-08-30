import json
import os
from typing import List, Optional
from .models import Score

class ScoreStorage:
    def __init__(self, file_path: str = "scoreboard_data.json"):
        self.file_path = file_path
        self._ensure_file()

    def _ensure_file(self):
        if not os.path.exists(self.file_path):
            self._write([])

    def _read(self) -> List[dict]:
        try:
            with open(self.file_path, "r") as f:
                data = json.load(f)
                if not isinstance(data, list):
                    return []
                return data
        except (json.JSONDecodeError, FileNotFoundError):
            return []

    def _write(self, data: List[dict]):
        with open(self.file_path, "w") as f:
            json.dump(data, f, indent=2)

    def add_score(self, score: Score) -> Score:
        scores = self._read()
        scores.append(score.to_dict())
        self._write(scores)
        return score

    def get_top_scores(self, limit: int = 10) -> List[Score]:
        scores = self._read()
        # Sort by score descending, then by timestamp ascending (earlier first)
        scores.sort(key=lambda s: (-s.get("score", 0), s.get("timestamp", "")))
        return [Score.from_dict(s) for s in scores[:limit]]

    def get_scores_by_player(self, player_name: str) -> List[Score]:
        scores = self._read()
        return [Score.from_dict(s) for s in scores if s.get("player_name") == player_name]