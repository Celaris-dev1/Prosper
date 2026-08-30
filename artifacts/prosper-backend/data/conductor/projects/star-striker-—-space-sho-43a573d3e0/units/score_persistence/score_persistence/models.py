import json
import os

class ScoreModel:
    def __init__(self, storage_path='.score.json'):
        self.storage_path = storage_path
        self.load()

    def load(self):
        if os.path.exists(self.storage_path):
            with open(self.storage_path, 'r') as f:
                self.data = json.load(f)
        else:
            self.data = {'high_score': 0, 'current_score': 0}

    def save(self):
        with open(self.storage_path, 'w') as f:
            json.dump(self.data, f)

    def update_score(self, score_type, value):
        if score_type in self.data:
            self.data[score_type] = value
            self.save()

    def get_score(self, score_type):
        return self.data.get(score_type, 0)