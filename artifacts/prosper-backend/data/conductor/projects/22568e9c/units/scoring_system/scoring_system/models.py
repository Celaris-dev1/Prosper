class Score:
    def __init__(self, player_id, level_id, time_taken, coins_collected):
        self.player_id = player_id
        self.level_id = level_id
        self.time_taken = time_taken
        self.coins_collected = coins_collected

    def to_dict(self):
        return {
            "player_id": self.player_id,
            "level_id": self.level_id,
            "time_taken": self.time_taken,
            "coins_collected": self.coins_collected
        }

class HighScore(Score):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rank = None

    def to_dict(self):
        score_dict = super().to_dict()
        score_dict["rank"] = self.rank
        return score_dict