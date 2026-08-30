"""
Unit tests for PlayerController.
"""

import unittest
from player_controller import PlayerController, InputState

class MockPlayer:
    """Simple mock player for testing."""
    def __init__(self):
        self.x = 0
        self.y = 0
        self.vx = 0
        self.vy = 0
        self.facing = 'right'
        self.animation = None

    def set_animation(self, name):
        self.animation = name

class MockCamera:
    """Simple mock camera."""
    def __init__(self):
        self.center_x = 0
        self.center_y = 0

    def center_on(self, x, y):
        self.center_x = x
        self.center_y = y

class TestPlayerController(unittest.TestCase):
    def setUp(self):
        self.player = MockPlayer()
        self.camera = MockCamera()
        self.controller = PlayerController(
            player=self.player,
            camera=self.camera,
            speed=200.0,
            acceleration=800.0,
            friction=600.0,
            max_speed=300.0,
            jump_velocity=-400.0,
            gravity=800.0
        )

    def test_initial_state(self):
        self.assertEqual(self.controller.get_state(), 'idle')
        self.assertTrue(self.controller.is_on_ground())

    def test_movement_right(self):
        input_state = InputState()
        input_state.right = True
        self.controller.set_input_state(input_state)
        self.controller.update(0.1)
        self.assertGreater(self.player.x, 0)
        self.assertGreater(self.player.vx, 0)

    def test_movement_left(self):
        input_state = InputState()
        input_state.left = True
        self.controller.set_input_state(input_state)
        self.controller.update(0.1)
        self.assertLess(self.player.x, 0)
        self.assertLess(self.player.vx, 0)

    def test_jump(self):
        input_state = InputState()
        input_state.jump_pressed = True
        self.controller.set_input_state(input_state)
        self.controller.update(0.1)
        self.assertLess(self.player.vy, 0)  # negative = upward
        self.assertFalse(self.controller.is_on_ground())

    def test_animation_walk(self):
        input_state = InputState()
        input_state.right = True
        self.controller.set_input_state(input_state)
        self.controller.update(0.1)
        self.assertEqual(self.player.animation, 'walk')

    def test_animation_idle(self):
        input_state = InputState()
        self.controller.set_input_state(input_state)
        self.controller.update(0.1)
        self.assertEqual(self.player.animation, 'idle')

    def test_camera_follow(self):
        input_state = InputState()
        input_state.right = True
        self.controller.set_input_state(input_state)
        self.controller.update(0.1)
        self.assertEqual(self.camera.center_x, self.player.x)
        self.assertEqual(self.camera.center_y, self.player.y)

    def test_friction_stops_player(self):
        # Move right
        input_state = InputState()
        input_state.right = True
        self.controller.set_input_state(input_state)
        self.controller.update(0.5)
        # Then release
        input_state.right = False
        self.controller.set_input_state(input_state)
        self.controller.update(1.0)
        self.assertAlmostEqual(self.player.vx, 0, places=1)

if __name__ == '__main__':
    unittest.main()