import random
import unittest

from obstacles.models import Obstacle, ObstacleType
from obstacles.services import generate_obstacles, is_position_blocked, find_clear_position


class TestObstacleGeneration(unittest.TestCase):
    def test_generate_obstacles_count(self):
        obstacles = generate_obstacles(10, 10, 5, seed=42)
        self.assertEqual(len(obstacles), 5)

    def test_generate_obstacles_no_overlap(self):
        obstacles = generate_obstacles(10, 10, 20, seed=1)
        positions = [(o.x, o.y) for o in obstacles]
        self.assertEqual(len(positions), len(set(positions)))

    def test_generate_obstacles_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            generate_obstacles(0, 10, 1)

    def test_generate_obstacles_too_many(self):
        with self.assertRaises(ValueError):
            generate_obstacles(2, 2, 5)


class TestCollision(unittest.TestCase):
    def setUp(self):
        self.obstacles = [
            Obstacle(1, 2, ObstacleType.ROCK),
            Obstacle(3, 4, ObstacleType.WALL),
        ]

    def test_blocked_position(self):
        self.assertTrue(is_position_blocked((1, 2), self.obstacles))

    def test_free_position(self):
        self.assertFalse(is_position_blocked((0, 0), self.obstacles))


class TestFindClearPosition(unittest.TestCase):
    def test_find_clear_position(self):
        obstacles = [Obstacle(0, 0, ObstacleType.ROCK)]
        pos = find_clear_position(2, 2, obstacles, rng=random.Random(0))
        self.assertIsNotNone(pos)
        self.assertNotIn(pos, [(o.x, o.y) for o in obstacles])

    def test_find_clear_position_full(self):
        obstacles = [
            Obstacle(x, y, ObstacleType.ROCK)
            for x in range(2)
            for y in range(2)
        ]
        pos = find_clear_position(2, 2, obstacles)
        self.assertIsNone(pos)


if __name__ == "__main__":
    unittest.main()