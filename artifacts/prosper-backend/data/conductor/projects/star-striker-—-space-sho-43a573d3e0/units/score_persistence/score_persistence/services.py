from .models import ScoreModel

class ScoreService:
    def __init__(self, model=None):
        self.model = model or ScoreModel()

    def set_high_score(self, score):
        self.model.update_score('high_score', score)

    def set_current_score(self, score):
        self.model.update_score('current_score', score)

    def get_high_score(self):
        return self.model.get_score('high_score')

    def get_current_score(self):
        return self.model.get_score('current_score')

    def reset_current_score(self):
        self.model.update_score('current_score', 0)