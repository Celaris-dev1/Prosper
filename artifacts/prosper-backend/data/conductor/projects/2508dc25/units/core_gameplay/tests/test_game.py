"""Unit tests for core gameplay logic."""
import unittest
from ..game import Game
from ..player import Player
from ..obstacle import Obstacle
from ..score import Score


class TestPlayer(unittest.TestCase):
    def setUp(self):
        self.player = Player(x=100, y=500, width=50, height=30, speed=100)

    def test_move_left(self):
        self.player.move_left(1.0)
        self.assertEqual(self.player.x, 0.0)  # clamped to 0

    def test_move_right_clamped(self):
        self.player.move_right(1.0, screen_width=200)
        self.assertEqual(self.player.x, 150.0)  # 100 + 100 = 200, but width=50 so max is 150

    def test_update_with_input(self):
        self.player.update(1.0, {"left": True}, screen_width=200)
        self.assertEqual(self.player.x, 0.0)
        self.player.update(1.0, {"right": True}, screen_width=200)
        self.assertEqual(self.player.x, 100.0)  # from 0 to 100


class TestObstacle(unittest.TestCase):
    def test_update_moves_down(self):
        obs = Obstacle(x=0, y=0, width=10, height=10, speed=50)
        obs.update(1.0)
        self.assertEqual(obs.y, 50.0)

    def test_is_off_screen(self):
        obs = Obstacle(x=0, y=100, width=10, height=10, speed=50)
        self.assertFalse(obs.is_off_screen(150))
        obs.y = 151
        self.assertTrue(obs.is_off_screen(150))


class TestScore(unittest.TestCase):
    def test_add_and_reset(self):
        score = Score()
        score.add(5)
        self.assertEqual(score.value, 5)
        score.reset()
        self.assertEqual(score.value, 0)


class TestGame(unittest.TestCase):
    def setUp(self):
        self.game = Game(screen_width=200, screen_height=200, player_speed=100,
                         obstacle_speed=50, spawn_interval=0.1, score_threshold=3)

    def test_initial_state(self):
        self.assertFalse(self.game.game_over)
        self.assertEqual(self.game.score.value, 0)
        self.assertEqual(len(self.game.obstacles), 0)

    def test_spawn_obstacle(self):
        self.game.spawn_obstacle()
        self.assertEqual(len(self.game.obstacles), 1)
        self.assertEqual(self.game.obstacles[0].y, -self.game.obstacles[0].height)

    def test_update_spawns_obstacles(self):
        self.game.update(0.1, {})
        self.assertEqual(len(self.game.obstacles), 1)

    def test_collision_detection(self):
        # Place player and obstacle overlapping
        self.game.player.x = 0
        self.game.player.y = 0
        self.game.obstacles.append(Obstacle(x=0, y=0, width=10, height=10, speed=0))
        self.game.update(0.0, {})
        self.assertTrue(self.game.game_over)
        self.assertFalse(self.game.win)

    def test_score_increment_and_win(self):
        # Force obstacles to pass player
        self.game.player.y = 100
        self.game.player.height = 30
        # Create an obstacle that will pass below the player
        obs = Obstacle(x=0, y=50, width=10, height=10, speed=100)
        self.game.obstacles.append(obs)
        # Update enough to move obstacle below player bottom (100+30=130)
        self.game.update(1.0, {})
        self.assertEqual(self.game.score.value, 1)
        # Add two more to reach threshold
        for _ in range(2):
            obs2 = Obstacle(x=0, y=50, width=10, height=10, speed=100)
            self.game.obstacles.append(obs2)
            self.game.update(1.0, {})
        self.assertTrue(self.game.game_over)
        self.assertTrue(self.game.win)

    def test_reset(self):
        self.game.update(0.1, {})
        self.game.reset()
        self.assertFalse(self.game.game_over)
        self.assertEqual(self.game.score.value, 0)
        self.assertEqual(len(self.game.obstacles), 0)


if __name__ == "__main__":
    unittest.main()