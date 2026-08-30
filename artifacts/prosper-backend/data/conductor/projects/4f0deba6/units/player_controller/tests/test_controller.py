"""Unit tests for PlayerController."""
import unittest
from player_controller import PlayerController, PlayerInput, CollisionInfo
from player_controller.physics import PhysicsConfig

class TestPlayerController(unittest.TestCase):
    def setUp(self):
        self.config = PhysicsConfig()
        self.controller = PlayerController(config=self.config)

    def test_initial_state(self):
        self.assertEqual(self.controller.state.name, "IDLE")
        self.assertEqual(self.controller.x, 0.0)
        self.assertEqual(self.controller.y, 0.0)

    def test_run_right(self):
        input = PlayerInput(right=True)
        collision = CollisionInfo(on_ground=True)
        self.controller.update(input, collision, 1/60)
        self.assertGreater(self.controller.vx, 0)
        self.assertEqual(self.controller.state.name, "RUN")

    def test_friction_stops(self):
        input = PlayerInput(right=True)
        collision = CollisionInfo(on_ground=True)
        for _ in range(30):
            self.controller.update(input, collision, 1/60)
        input = PlayerInput()
        for _ in range(60):
            self.controller.update(input, collision, 1/60)
        self.assertLess(abs(self.controller.vx), 1.0)

    def test_single_jump(self):
        input = PlayerInput(jump_pressed=True)
        collision = CollisionInfo(on_ground=True)
        self.controller.update(input, collision, 1/60)
        self.assertLess(self.controller.vy, 0)  # moving up
        self.assertEqual(self.controller.state.name, "JUMP")

    def test_double_jump(self):
        # First jump
        input = PlayerInput(jump_pressed=True)
        collision = CollisionInfo(on_ground=True)
        self.controller.update(input, collision, 1/60)
        # Simulate being in air, then press jump again
        input = PlayerInput(jump_pressed=True)
        collision = CollisionInfo(on_ground=False)
        self.controller.update(input, collision, 1/60)
        self.assertLess(self.controller.vy, 0)
        self.assertEqual(self.controller.state.name, "DOUBLE_JUMP")

    def test_coyote_time(self):
        # Leave ground, then jump within coyote window
        input = PlayerInput()
        collision = CollisionInfo(on_ground=False)
        self.controller.update(input, collision, 1/60)
        # Now press jump while still in coyote time (0.1s)
        input = PlayerInput(jump_pressed=True)
        self.controller.update(input, collision, 1/60)
        self.assertLess(self.controller.vy, 0)

    def test_wall_slide(self):
        # Set up wall on right, falling
        self.controller.vy = 500
        input = PlayerInput()
        collision = CollisionInfo(on_ground=False, on_wall_right=True)
        self.controller.update(input, collision, 1/60)
        self.assertLessEqual(self.controller.vy, self.config.wall_slide_speed)
        self.assertEqual(self.controller.state.name, "WALL_SLIDE")

    def test_wall_jump(self):
        # On wall, press jump
        self.controller.vy = 500
        input = PlayerInput(jump_pressed=True)
        collision = CollisionInfo(on_ground=False, on_wall_right=True)
        self.controller.update(input, collision, 1/60)
        self.assertLess(self.controller.vx, 0)  # jump away from wall
        self.assertLess(self.controller.vy, 0)

    def test_invalid_delta_time(self):
        with self.assertRaises(ValueError):
            self.controller.update(PlayerInput(), CollisionInfo(), 0)

if __name__ == "__main__":
    unittest.main()