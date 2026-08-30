import unittest
from obstacles import ObstacleManager, Position

class TestObstacleManager(unittest.TestCase):
    def setUp(self):
        self.manager = ObstacleManager(10, 10)

    def test_add_obstacle(self):
        self.manager.add_obstacle(Position(2, 3))
        self.assertTrue(self.manager.is_obstacle(2, 3))
        self.assertEqual(len(self.manager.get_obstacles()), 1)

    def test_add_obstacle_out_of_bounds(self):
        with self.assertRaises(ValueError):
            self.manager.add_obstacle(Position(10, 10))

    def test_add_duplicate_obstacle(self):
        self.manager.add_obstacle(Position(1, 1))
        with self.assertRaises(ValueError):
            self.manager.add_obstacle(Position(1, 1))

    def test_generate_random(self):
        obstacles = self.manager.generate_random(5, seed=42)
        self.assertEqual(len(obstacles), 5)
        # Ensure no duplicates
        positions = [(o.position.x, o.position.y) for o in obstacles]
        self.assertEqual(len(set(positions)), 5)

    def test_generate_maze(self):
        # Use odd dimensions
        manager = ObstacleManager(9, 9)
        obstacles = manager.generate_maze(seed=1)
        self.assertGreater(len(obstacles), 0)
        # Ensure start cell (1,1) is free
        self.assertFalse(manager.is_obstacle(1, 1))

    def test_to_dict(self):
        self.manager.add_obstacle(Position(0, 0))
        data = self.manager.to_dict()
        self.assertEqual(data["width"], 10)
        self.assertEqual(data["height"], 10)
        self.assertEqual(len(data["obstacles"]), 1)
        self.assertEqual(data["obstacles"][0]["x"], 0)
        self.assertEqual(data["obstacles"][0]["y"], 0)

if __name__ == "__main__":
    unittest.main()