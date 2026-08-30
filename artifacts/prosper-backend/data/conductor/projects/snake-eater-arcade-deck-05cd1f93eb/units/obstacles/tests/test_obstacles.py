"""Unit tests for the obstacles service."""

import unittest

from obstacles.models import Maze, Obstacle, ObstacleType
from obstacles.services import ObstacleService


class TestObstacleModel(unittest.TestCase):
    def test_obstacle_creation(self):
        obs = Obstacle(x=1, y=2, obstacle_type=ObstacleType.WALL)
        self.assertEqual(obs.x, 1)
        self.assertEqual(obs.y, 2)
        self.assertEqual(obs.obstacle_type, ObstacleType.WALL)

    def test_obstacle_negative_coordinates_raises(self):
        with self.assertRaises(ValueError):
            Obstacle(x=-1, y=0, obstacle_type=ObstacleType.BLOCK)

    def test_obstacle_invalid_type_raises(self):
        with self.assertRaises(TypeError):
            Obstacle(x=0, y=0, obstacle_type="wall")  # type: ignore

    def test_maze_creation(self):
        maze = Maze(width=5, height=5)
        self.assertEqual(maze.width, 5)
        self.assertEqual(maze.height, 5)
        self.assertEqual(len(maze.obstacles), 0)

    def test_maze_invalid_dimensions_raises(self):
        with self.assertRaises(ValueError):
            Maze(width=0, height=5)

    def test_maze_out_of_bounds_obstacle_raises(self):
        with self.assertRaises(ValueError):
            Maze(
                width=3,
                height=3,
                obstacles=[Obstacle(x=5, y=5, obstacle_type=ObstacleType.WALL)],
            )

    def test_maze_has_obstacle_at(self):
        obs = Obstacle(x=1, y=1, obstacle_type=ObstacleType.SPIKE)
        maze = Maze(width=3, height=3, obstacles=[obs])
        self.assertTrue(maze.has_obstacle_at(1, 1))
        self.assertFalse(maze.has_obstacle_at(0, 0))

    def test_maze_get_obstacle_at(self):
        obs = Obstacle(x=2, y=0, obstacle_type=ObstacleType.BLOCK)
        maze = Maze(width=4, height=4, obstacles=[obs])
        self.assertEqual(maze.get_obstacle_at(2, 0), obs)
        self.assertIsNone(maze.get_obstacle_at(0, 0))


class TestObstacleService(unittest.TestCase):
    def setUp(self):
        self.service = ObstacleService(random_seed=42)

    def test_generate_maze_dimensions(self):
        maze = self.service.generate_maze(width=10, height=8, density=0.3)
        self.assertEqual(maze.width, 10)
        self.assertEqual(maze.height, 8)
        self.assertLessEqual(len(maze.obstacles), 10 * 8)

    def test_generate_maze_density_zero(self):
        maze = self.service.generate_maze(width=5, height=5, density=0.0)
        self.assertEqual(len(maze.obstacles), 0)

    def test_generate_maze_density_one(self):
        maze = self.service.generate_maze(width=3, height=3, density=1.0)
        self.assertEqual(len(maze.obstacles), 9)

    def test_generate_maze_invalid_density(self):
        with self.assertRaises(ValueError):
            self.service.generate_maze(width=5, height=5, density=1.5)

    def test_generate_maze_invalid_dimensions(self):
        with self.assertRaises(ValueError):
            self.service.generate_maze(width=0, height=5)

    def test_generate_maze_empty_obstacle_types(self):
        with self.assertRaises(ValueError):
            self.service.generate_maze(width=5, height=5, obstacle_types=[])

    def test_is_collision_with_obstacle(self):
        maze = Maze(
            width=5,
            height=5,
            obstacles=[Obstacle(x=2, y=2, obstacle_type=ObstacleType.WALL)],
        )
        self.assertTrue(self.service.is_collision(maze, 2, 2))
        self.assertFalse(self.service.is_collision(maze, 1, 1))

    def test_is_collision_out_of_bounds(self):
        maze = Maze(width=5, height=5)
        self.assertTrue(self.service.is_collision(maze, -1, 0))
        self.assertTrue(self.service.is_collision(maze, 5, 0))

    def test_is_collision_invalid_maze_type(self):
        with self.assertRaises(TypeError):
            self.service.is_collision("not a maze", 0, 0)  # type: ignore

    def test_get_obstacle_at(self):
        obs = Obstacle(x=1, y=1, obstacle_type=ObstacleType.SPIKE)
        maze = Maze(width=3, height=3, obstacles=[obs])
        self.assertEqual(self.service.get_obstacle_at(maze, 1, 1), obs)
        self.assertIsNone(self.service.get_obstacle_at(maze, 0, 0))

    def test_get_obstacle_at_out_of_bounds(self):
        maze = Maze(width=3, height=3)
        self.assertIsNone(self.service.get_obstacle_at(maze, 5, 5))


if __name__ == "__main__":
    unittest.main()