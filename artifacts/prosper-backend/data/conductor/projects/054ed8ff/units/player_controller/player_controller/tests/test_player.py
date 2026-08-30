import unittest
from player_controller.player import Player, PlayerState
from player_controller.fsm import AnimationFSM
from player_controller.constants import (
    MOVE_SPEED,
    JUMP_VELOCITY,
    DOUBLE_JUMP_VELOCITY,
    COYOTE_TIME,
    WALL_SLIDE_MAX_FALL_SPEED,
    GRAVITY,
)

class TestPlayer(unittest.TestCase):
    def setUp(self):
        self.player = Player(x=0, y=0)

    def test_initial_state(self):
        self.assertEqual(self.player.state, PlayerState.IDLE)
        self.assertEqual(self.player.x, 0)
        self.assertEqual(self.player.y, 0)
        self.assertEqual(self.player.vx, 0)
        self.assertEqual(self.player.vy, 0)
        self.assertTrue(self.player.on_ground is False)
        self.assertEqual(self.player.jumps_left, 2)

    def test_run_right(self):
        self.player.set_on_ground(True)
        self.player.update(0.1, {"right": True})
        self.assertAlmostEqual(self.player.vx, MOVE_SPEED)
        self.assertAlmostEqual(self.player.x, MOVE_SPEED * 0.1)
        self.assertEqual(self.player.state, PlayerState.RUN)
        self.assertEqual(self.player.facing, 1)

    def test_run_left(self):
        self.player.set_on_ground(True)
        self.player.update(0.1, {"left": True})
        self.assertAlmostEqual(self.player.vx, -MOVE_SPEED)
        self.assertAlmostEqual(self.player.x, -MOVE_SPEED * 0.1)
        self.assertEqual(self.player.state, PlayerState.RUN)
        self.assertEqual(self.player.facing, -1)

    def test_jump(self):
        self.player.set_on_ground(True)
        self.player.update(0.01, {"jump_pressed": True})
        self.assertAlmostEqual(self.player.vy, JUMP_VELOCITY)
        self.assertFalse(self.player.on_ground)
        self.assertEqual(self.player.jumps_left, 1)
        self.assertEqual(self.player.state, PlayerState.JUMP)

    def test_double_jump(self):
        # First jump
        self.player.set_on_ground(True)
        self.player.update(0.01, {"jump_pressed": True})
        # Simulate being in air for a while
        self.player.update(0.1, {})
        # Second jump
        self.player.update(0.01, {"jump_pressed": True})
        self.assertAlmostEqual(self.player.vy, DOUBLE_JUMP_VELOCITY)
        self.assertEqual(self.player.jumps_left, 0)
        self.assertEqual(self.player.state, PlayerState.DOUBLE_JUMP)

    def test_coyote_time(self):
        # Start on ground, then leave ground without jumping
        self.player.set_on_ground(True)
        self.player.update(0.01, {})  # still on ground
        self.player.set_on_ground(False)
        # Within coyote time, jump should work
        self.player.update(0.05, {"jump_pressed": True})
        self.assertAlmostEqual(self.player.vy, JUMP_VELOCITY)
        self.assertEqual(self.player.jumps_left, 1)

    def test_coyote_time_expired(self):
        self.player.set_on_ground(True)
        self.player.set_on_ground(False)
        # Wait longer than coyote time
        self.player.update(COYOTE_TIME + 0.01, {})
        self.player.update(0.01, {"jump_pressed": True})
        # Should not jump (no ground, no coyote, no double jump left)
        self.assertNotAlmostEqual(self.player.vy, JUMP_VELOCITY)
        self.assertEqual(self.player.state, PlayerState.FALL)

    def test_wall_slide(self):
        self.player.set_on_ground(False)
        self.player.set_wall_slide(True)
        self.player.vy = 500.0  # fast fall
        self.player.update(0.1, {})
        self.assertLessEqual(self.player.vy, WALL_SLIDE_MAX_FALL_SPEED)
        self.assertEqual(self.player.state, PlayerState.WALL_SLIDE)

    def test_animation_fsm(self):
        fsm = AnimationFSM()
        self.assertEqual(fsm.get_animation(PlayerState.IDLE), "idle")
        self.assertEqual(fsm.get_animation(PlayerState.RUN), "run")
        self.assertEqual(fsm.get_animation(PlayerState.JUMP), "jump")
        self.assertEqual(fsm.get_animation(PlayerState.DOUBLE_JUMP), "double_jump")
        self.assertEqual(fsm.get_animation(PlayerState.FALL), "fall")
        self.assertEqual(fsm.get_animation(PlayerState.WALL_SLIDE), "wall_slide")

if __name__ == "__main__":
    unittest.main()