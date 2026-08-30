import unittest

from core_gameplay.models import Direction, Point, GameConfig
from core_gameplay.services import GameEngine


class TestGameEngine(unittest.TestCase):
    def setUp(self):
        self.config = GameConfig(width=10, height=10, initial_snake_length=3)
        self.engine = GameEngine(self.config)
        self.state = self.engine.start()

    def test_start(self):
        self.assertEqual(self.state.status, 'PLAYING')
        self.assertEqual(len(self.state.snake.body), 3)
        self.assertEqual(self.state.snake.direction, Direction.RIGHT)

    def test_change_direction_valid(self):
        self.assertTrue(self.engine.change_direction(Direction.UP))
        self.assertEqual(self.state.snake.direction, Direction.UP)

    def test_change_direction_opposite(self):
        self.assertFalse(self.engine.change_direction(Direction.LEFT))
        self.assertEqual(self.state.snake.direction, Direction.RIGHT)

    def test_change_direction_invalid_type(self):
        with self.assertRaises(ValueError):
            self.engine.change_direction("UP")

    def test_wall_collision(self):
        # Move snake to right edge
        for _ in range(self.config.width - 1):
            self.engine.tick()
        self.assertEqual(self.state.status, 'LOST')

    def test_self_collision(self):
        # Force a self-collision by moving into own body
        # Start: head at (5,5), body (4,5),(3,5)
        # Move up, then left, then down to hit body
        self.engine.change_direction(Direction.UP)
        self.engine.tick()
        self.engine.change_direction(Direction.LEFT)
        self.engine.tick()
        self.engine.change_direction(Direction.DOWN)
        self.engine.tick()
        self.assertEqual(self.state.status, 'LOST')

    def test_food_consumption(self):
        # Place food directly in front of head
        head = self.state.snake.head()
        food_pos = Point(head.x + 1, head.y)
        self.state.food = food_pos
        self.engine.tick()
        self.assertEqual(self.state.score, self.config.food_score)
        self.assertEqual(self.state.snake.growth_pending, 1)

    def test_powerup_spawn_and_collect(self):
        # Force a powerup to spawn at a known location
        # We'll manually add a powerup in front of head
        head = self.state.snake.head()
        pu_pos = Point(head.x + 1, head.y)
        from core_gameplay.models import PowerUp
        self.state.powerups.append(PowerUp(position=pu_pos, kind='shield', duration=5))
        self.engine.tick()
        self.assertTrue(self.state.shield_active)
        self.assertEqual(self.state.shield_remaining, 5)
        self.assertEqual(self.state.score, self.config.powerup_score)


if __name__ == '__main__':
    unittest.main()