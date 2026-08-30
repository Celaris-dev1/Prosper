from dataclasses import dataclass
from datetime import datetime


@dataclass
class ScoreEntry:
    id: int
    player_name: str
    score: int
    level: int
    timestamp: datetime

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "player_name": self.player_name,
            "score": self.score,
            "level": self.level,
            "timestamp": self.timestamp.isoformat(),
        }