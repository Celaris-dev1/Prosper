import unittest
from .services import LevelGenerator, LevelValidator
from .models import Level, Platform, Coin, GoalFlag

class TestLevelSystem(unittest.TestCase):

    def test_level_generation(self):
        level_data = {
            'id': 'test',
            'platforms': [{'x': 0, 'y': 0, 'width': 100, 'height': 20}],
            'coins': [{'x': 50, 'y': -20}],
            'goal_flag': {'x': 100, 'y': 0}
        }
        level = LevelGenerator.generate_level(level_data)
        self.assertIsInstance(level, Level)
        self.assertEqual(len(level.platforms), 1)
        self.assertEqual(len(level.coins), 1)
        self.assertIsNotNone(level.goal_flag)

    def test_level_validation(self):
        level = Level('test', [], [], None)
        with self.assertRaises(ValueError):
            LevelValidator.validate_level(level)

if __name__ == '__main__':
    unittest.main()