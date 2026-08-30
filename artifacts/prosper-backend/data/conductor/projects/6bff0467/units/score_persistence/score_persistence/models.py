from dataclasses import dataclass

@dataclass
class Score:
    """
    Represents a single player score entry.
    """
    player_name: str
    score: int

    def to_dict(self) -> dict:
        """Converts the Score object to a dictionary."""
        return {"player_name": self.player_name, "score": self.score}

    @classmethod
    def from_dict(cls, data: dict) -> "Score":
        """Creates a Score object from a dictionary."""
        if not isinstance(data, dict):
            raise TypeError("Input data must be a dictionary.")
        if "player_name" not in data or "score" not in data:
            raise ValueError("Missing 'player_name' or 'score' in data.")
        return cls(player_name=data["player_name"], score=data["score"])