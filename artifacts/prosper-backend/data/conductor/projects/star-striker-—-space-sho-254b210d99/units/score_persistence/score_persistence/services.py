from .models import ScoreModel

class ScoreService:
    def __init__(self):
        self.score_model = ScoreModel()

    def get_high_score(self):
        return self.score_model.score["high_score"]

    def get_current_score(self):
        return self.score_model.score["current_score"]

    def update_score(self, new_score, is_high_score=False):
        self.score_model.update_score(new_score, is_high_score)

    def reset_current_score(self):
        self.score_model.reset_score()