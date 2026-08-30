import unittest
from unittest.mock import Mock
from player_controller.services import PlayerController
import pygame

class TestPlayerController(unittest.TestCase):

    def setUp(self):
        self.game_mock = Mock()
        self.game_mock.screen = Mock()
        self.game_mock.screen.get_height = lambda: 600
        self.game_mock.player = Mock()
        self.game_mock.player.rect = Mock()
        self.game_mock.player.rect.bottom = 500
        self.controller = PlayerController(self.game_mock)

    def test_move_right(self):
        keys = {pygame.K_RIGHT: True}
        self.controller.update(keys)
        self.assertEqual(self.game_mock.player.rect.x, 5)

    def test_jump(self):
        keys = {pygame.K_SPACE: True}
        self.controller.update(keys)
        self.assertLess(self.game_mock.player.rect.y, 500)
        self.assertEqual(self.controller.jump_cooldown, 29)

    def test_input_validation(self):
        with self.assertRaises(ValueError):
            self.controller.validate_input([pygame.K_UP])  # UP is not a valid key for this controller

if __name__ == '__main__':
    unittest.main()