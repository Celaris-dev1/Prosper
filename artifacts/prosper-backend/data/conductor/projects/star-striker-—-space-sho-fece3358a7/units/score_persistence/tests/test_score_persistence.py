import unittest
from score_persistence.services import ScoreService
import os

class TestScorePersistence(unittest.TestCase):

    def setUp(self):
        self.service = ScoreService()
        self.test_file = '.test_score.json'
        # Ensure clean start
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def tearDown(self):
        if os.path.exists(self.test_file):
            os.remove(self.test_file)

    def test_initial_scores(self):
        self.assertEqual(self.service.get_high_score(), 0)
        self.assertEqual(self.service.get_current_score(), 0)

    def test_set_and_get_high_score(self):
        self.service.set_high_score(100)
        self.assertEqual(self.service.get_high_score(), 100)

    def test_set_and_get_current_score(self):
        self.service.set_current_score(50)
        self.assertEqual(self.service.get_current_score(), 50)

    def test_reset_current_score(self):
        self.service.set_current_score(200)
        self.service.reset_current_score()
        self.assertEqual(self.service.get_current_score(), 0)

    def test_persistence(self):
        service1 = ScoreService(ScoreModel(self.test_file))
        service1.set_high_score(150)
        service1.set_current_score(75)
        
        service2 = ScoreService(ScoreModel(self.test_file))
        self.assertEqual(service2.get_high_score(), 150)
        self.assertEqual(service2.get_current_score(), 75)

if __name__ == '__main__':
    unittest.main()