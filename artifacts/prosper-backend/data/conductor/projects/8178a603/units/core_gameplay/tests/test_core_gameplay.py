import unittest
from unittest.mock import patch

from core_gameplay.models import GameState, Player, FallingObject, ObjectType
from core_gameplay.services import GameService


class TestGameService(unittest.TestCase):
    def setUp(self):
        self.service = GameService()
        self.state = self.service.new_game()

    def test_new_game_initializes_state(self):
        self.assertIsNotNone(self.state)
        self.assertEqual(self.state.score, 0)
        self.assertEqual(self.state.lives, 3)
        self.assertFalse(self.state.game_over)
        self.assertFalse(self.state.win)
        self.assertEqual(self.state.player.x, (GameService.CANVAS_WIDTH - GameService.BASKET_WIDTH) / 2)
        self.assertEqual(self.state.player.y, GameService.BASKET_Y)

    def test_move_player_left(self):
        initial_x = self.state.player.x
        self.service.move_player("left", 0.1)
        self.assertLess(self.state.player.x, initial_x)

    def test_move_player_right(self):
        initial_x = self.state.player.x
        self.service.move_player("right", 0.1)
        self.assertGreater(self.state.player.x, initial_x)

    def test_move_player_clamps_left(self):
        self.state.player.x = 0
        self.service.move_player("left", 1.0)
        self.assertEqual(self.state.player.x, 0)

    def test_move_player_clamps_right(self):
        self.state.player.x = GameService.CANVAS_WIDTH - GameService.BASKET_WIDTH
        self.service.move_player("right", 1.0)
        self.assertEqual(self.state.player.x, GameService.CANVAS_WIDTH - GameService.BASKET_WIDTH)

    def test_move_player_invalid_direction(self):
        with self.assertRaises(ValueError):
            self.service.move_player("up", 0.1)

    def test_update_spawns_object_after_interval(self):
        self.state.time_since_spawn = GameService.SPAWN_INTERVAL - 0.01
        with patch("core_gameplay.services.random.random", return_value=0.5):
            with patch("core_gameplay.services.random.uniform", return_value=150):
                self.service.update(0.02)
        self.assertEqual(len(self.state.objects), 1)

    def test_fruit_collision_increases_score(self):
        # Place a fruit directly above the basket
        fruit = FallingObject(
            obj_type=ObjectType.FRUIT,
            x=self.state.player.x + self.state.player.width / 2,
            y=self.state.player.y,
            radius=GameService.FRUIT_RADIUS,
            speed=0,
        )
        self.state.objects.append(fruit)
        self.service.update(0.01)
        self.assertEqual(self.state.score, 10)
        self.assertEqual(len(self.state.objects), 0)

    def test_bomb_collision_decreases_lives(self):
        bomb = FallingObject(
            obj_type=ObjectType.BOMB,
            x=self.state.player.x + self.state.player.width / 2,
            y=self.state.player.y,
            radius=GameService.BOMB_RADIUS,
            speed=0,
        )
        self.state.objects.append(bomb)
        self.service.update(0.01)
        self.assertEqual(self.state.lives, 2)
        self.assertEqual(len(self.state.objects), 0)

    def test_fruit_off_screen_decreases_lives(self):
        fruit = FallingObject(
            obj_type=ObjectType.FRUIT,
            x=100,
            y=GameService.CANVAS_HEIGHT + GameService.FRUIT_RADIUS + 1,
            radius=GameService.FRUIT_RADIUS,
            speed=0,
        )
        self.state.objects.append(fruit)
        self.service.update(0.01)
        self.assertEqual(self.state.lives, 2)
        self.assertEqual(len(self.state.objects), 0)

    def test_win_condition(self):
        self.state.score = GameService.WIN_SCORE - 10
        fruit = FallingObject(
            obj_type=ObjectType.FRUIT,
            x=self.state.player.x + self.state.player.width / 2,
            y=self.state.player.y,
            radius=GameService.FRUIT_RADIUS,
            speed=0,
        )
        self.state.objects.append(fruit)
        self.service.update(0.01)
        self.assertTrue(self.state.win)
        self.assertTrue(self.state.game_over)

    def test_lose_condition(self):
        self.state.lives = 1
        bomb = FallingObject(
            obj_type=ObjectType.BOMB,
            x=self.state.player.x + self.state.player.width / 2,
            y=self.state.player.y,
            radius=GameService.BOMB_RADIUS,
            speed=0,
        )
        self.state.objects.append(bomb)
        self.service.update(0.01)
        self.assertTrue(self.state.game_over)
        self.assertFalse(self.state.win)

    def test_update_after_game_over_does_nothing(self):
        self.state.game_over = True
        self.state.score = 0
        self.service.update(0.1)
        self.assertEqual(self.state.score, 0)
        self.assertEqual(len(self.state.objects), 0)


if __name__ == "__main__":
    unittest.main()