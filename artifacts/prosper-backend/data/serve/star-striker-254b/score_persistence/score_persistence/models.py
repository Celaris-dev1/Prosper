import json
import os

class ScoreModel:
    def __init__(self, file_path="score.json"):
        self.file_path = file_path
        self.load_score()

    def load_score(self):
        if os.path.exists(self.file_path):
            with open(self.file_path, 'r') as file:
                self.score = json.load(file)
        else:
            self.score = {"high_score": 0, "current_score": 0}

    def save_score(self):
        with open(self.file_path, 'w') as file:
            json.dump(self.score, file)

    def update_score(self, new_score, is_high_score=False):
        if is_high_score and new_score > self.score["high_score"]:
            self.score["high_score"] = new_score
        self.score["current_score"] = new_score
        self.save_score()

    def reset_score(self):
        self.score = {"high_score": self.score["high_score"], "current_score": 0}
        self.save_score()