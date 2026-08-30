import unittest
from score_persistence.services import ScoreService
import os

class TestScorePersistence(unittest.TestCase):

    def setUp(self):
        self.service = ScoreService()
        self.original_score_file = os.path.exists("score.json")

    def tearDown(self):
        if not self.original_score_file and os.path.exists("score.json"):
            os.remove("score.json")

    def test_initial_scores(self):
        self.assertEqual(self.service.get_high_score(), 0)
        self.assertEqual(self.service.get_current_score(), 0)

    def test_update_score(self):
        self.service.update_score(100)
        self.assertEqual(self.service.get_current_score(), 100)
        self.assertEqual(self.service.get_high_score(), 0)  # Not high score

    def test_update_high_score(self):
        self.service.update_score(100, is_high_score=True)
        self.assertEqual(self.service.get_high_score(), 100)

    def test_reset_score(self):
        self.service.update_score(100, is_high_score=True)
        self.service.reset_current_score()
        self.assertEqual(self.service.get_current_score(), 0)
        self.assertEqual(self.service.get_high_score(), 100)

if __name__ == '__main__':
    unittest.main()