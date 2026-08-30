"""
Unit tests for the Player Controller module.
"""

import unittest

from player_controller import (
    AnimationFSM,
    AnimationState,
    CameraFollow,
    InputAction,
    InputHandler,
    InputState,
    PlayerController,
)


class TestInputHandler(unittest.TestCase):
    def setUp(self):
        self.handler = InputHandler()

    def test_initial_state(self):
        state = self.handler.get_state()
        self.assertFalse(state.left)
        self.assertFalse(state.right)
        self.assertFalse(state.up)
        self.assertFalse(state.down)
        self.assertFalse(state.shoot)
        self.assertFalse(state.bomb)

    def test_key_event(self):
        self.handler.handle_key_event("ArrowLeft", True)
        state = self.handler.get_state()
        self.assertTrue(state.left)
        self.handler.handle_key_event("ArrowLeft", False)
        state = self.handler.get_state()
        self.assertFalse(state.left)

    def test_unknown_key_ignored(self):
        self.handler.handle_key_event("Unknown", True)
        state = self.handler.get_state()
        self.assertFalse(state.left)
        self.assertFalse(state.right)

    def test_pointer_event(self):
        self.handler.handle_pointer_event(0, 0, True)
        state = self.handler.get_state()
        self.assertTrue(state.shoot)
        self.handler.handle_pointer_event(0, 0, False)
        state = self.handler.get_state()
        self.assertFalse(state.shoot)

    def test_action_handler_called(self):
        calls = []
        self.handler.register_action_handler(InputAction.SHOOT, lambda is_down: calls.append(is_down))
        self.handler.handle_key_event("Space", True)
        self.assertEqual(calls, [True])
        self.handler.handle_key_event("Space", False)
        self.assertEqual(calls, [True, False])

    def test_to_vector(self):
        state = InputState(left=True, right=False, up=False, down=False)
        self.assertEqual(state.to_vector(), (-1.0, 0.0))
        state = InputState(left=True, right=False, up=True, down=False)
        vec = state.to_vector()
        self.assertAlmostEqual(vec[0], -0.7071067811865476)
        self.assertAlmostEqual(vec[1], -0.7071067811865476)


class TestAnimationFSM(unittest.TestCase):
    def setUp(self):
        self.fsm = AnimationFSM()

    def test_initial_state(self):
        self.assertEqual(self.fsm.get_state(), AnimationState.IDLE)

    def test_idle_to_moving(self):
        input_state = InputState(left=True)
        self.fsm.update(input_state)
        self.assertEqual(self.fsm.get_state(), AnimationState.MOVING)

    def test_moving_to_shooting(self):
        input_state = InputState(left=True, shoot=True)
        self.fsm.update(input_state)
        self.assertEqual(self.fsm.get_state(), AnimationState.SHOOTING)

    def test_shooting_to_bombing(self):
        input_state = InputState(bomb=True)
        self.fsm.update(input_state)
        self.assertEqual(self.fsm.get_state(), AnimationState.BOMBING)

    def test_hit_priority(self):
        input_state = InputState(bomb=True)
        self.fsm.update(input_state, is_hit=True)
        self.assertEqual(self.fsm.get_state(), AnimationState.HIT)

    def test_transition_callback(self):
        transitions = []
        self.fsm.register_transition_callback(AnimationState.MOVING, lambda old: transitions.append(old))
        self.fsm.update(InputState(left=True))
        self.assertEqual(transitions, [AnimationState.IDLE])


class TestCameraFollow(unittest.TestCase):
    def test_snap_to(self):
        cam = CameraFollow()
        cam.snap_to((100, 200))
        self.assertEqual(cam.camera_position, (100, 200))

    def test_update_smoothing(self):
        cam = CameraFollow(camera_position=(0, 0), lerp_factor=0.5)
        cam.update((100, 0), 1.0)
        # With lerp_factor=0.5 and delta_time=1, alpha = 1 - (0.5)^60 ≈ 1.0
        # So camera should be very close to target
        self.assertAlmostEqual(cam.camera_position[0], 100, places=1)
        self.assertAlmostEqual(cam.camera_position[1], 0, places=1)

    def test_offset(self):
        cam = CameraFollow(offset=(10, -10))
        cam.snap_to((100, 100))
        self.assertEqual(cam.camera_position, (110, 90))


class TestPlayerController(unittest.TestCase):
    def setUp(self):
        self.controller = PlayerController(initial_position=(0, 0), speed=100)

    def test_initial_state(self):
        self.assertEqual(self.controller.position, (0, 0))
        self.assertEqual(self.controller.velocity, (0, 0))
        self.assertEqual(self.controller.animation_fsm.get_state(), AnimationState.IDLE)

    def test_movement(self):
        self.controller.input_handler.handle_key_event("ArrowRight", True)
        self.controller.update(1.0)
        self.assertAlmostEqual(self.controller.position[0], 100.0)
        self.assertAlmostEqual(self.controller.position[1], 0.0)
        self.assertEqual(self.controller.animation_fsm.get_state(), AnimationState.MOVING)

    def test_diagonal_movement_normalized(self):
        self.controller.input_handler.handle_key_event("ArrowRight", True)
        self.controller.input_handler.handle_key_event("ArrowDown", True)
        self.controller.update(1.0)
        expected = 100 * 0.7071067811865476
        self.assertAlmostEqual(self.controller.position[0], expected)
        self.assertAlmostEqual(self.controller.position[1], expected)

    def test_shooting_animation(self):
        self.controller.input_handler.handle_key_event("Space", True)
        self.controller.update(0.0)
        self.assertEqual(self.controller.animation_fsm.get_state(), AnimationState.SHOOTING)

    def test_hit_state(self):
        self.controller.set_hit(True)
        self.assertEqual(self.controller.animation_fsm.get_state(), AnimationState.HIT)
        self.controller.set_hit(False)
        self.assertEqual(self.controller.animation_fsm.get_state(), AnimationState.IDLE)

    def test_camera_follows(self):
        self.controller.input_handler.handle_key_event("ArrowRight", True)
        self.controller.update(1.0)
        # Camera should be near player position
        self.assertAlmostEqual(self.controller.camera.camera_position[0], 100.0, places=1)

    def test_reset(self):
        self.controller.input_handler.handle_key_event("ArrowRight", True)
        self.controller.update(1.0)
        self.controller.reset((0, 0))
        self.assertEqual(self.controller.position, (0, 0))
        self.assertEqual(self.controller.velocity, (0, 0))
        self.assertEqual(self.controller.animation_fsm.get_state(), AnimationState.IDLE)


if __name__ == "__main__":
    unittest.main()