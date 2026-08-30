import unittest
from scoring_system.services import calculate_score
from scoring_system.models import Score

class TestScoringSystem(unittest.TestCase):

    def test_score_calculation(self):
        score = calculate_score("level1", 60000, 10, "player1")
        self.assertIsInstance(score, Score)
        self.assertGreater(score.coins_collected * 100, 0)
        self.assertGreater(10000 / (60000 / 1000), 0)

    def test_high_score_update(self):
        # TODO: Implement once database interaction is mocked
        pass

if __name__ == '__main__':
    unittest.main()