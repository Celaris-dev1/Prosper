import unittest
from player_controller import PlayerController


class TestPlayerController(unittest.TestCase):
    def setUp(self):
        self.pc = PlayerController()
        self.dt = 1.0 / 60.0  # 60 fps

    def test_initial_state(self):
        self.assertEqual(self.pc.position, [0.0, 0.0])
        self.assertEqual(self.pc.velocity, [0.0, 0.0])
        self.assertFalse(self.pc.on_ground)
        self.assertEqual(self.pc.state, 'idle')
        self.assertEqual(self.pc.animation_state, 'idle')
        self.assertEqual(self.pc.jumps_remaining, 2)

    def test_run_acceleration(self):
        # Move right for 1 second
        for _ in range(60):
            self.pc.update(self.dt, {'left': False, 'right': True, 'jump_pressed': False})
        self.assertGreater(self.pc.velocity[0], 0)
        self.assertLessEqual(self.pc.velocity[0], self.pc.config['max_speed'])
        self.assertEqual(self.pc.state, 'run')
        self.assertEqual(self.pc.animation_state, 'run')
        self.assertEqual(self.pc.facing, 1)

    def test_jump(self):
        # Place on ground
        self.pc.set_grounded(True)
        # Press jump
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': True})
        self.assertLess(self.pc.velocity[1], 0)  # moving up
        self.assertEqual(self.pc.state, 'jump')
        self.assertEqual(self.pc.animation_state, 'jump')
        self.assertEqual(self.pc.jumps_remaining, 1)

    def test_double_jump(self):
        # Start on ground, jump, then jump again mid-air
        self.pc.set_grounded(True)
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': True})
        # Simulate a few frames in air
        for _ in range(5):
            self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': False})
        # Now press jump again
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': True})
        self.assertEqual(self.pc.state, 'double_jump')
        self.assertEqual(self.pc.animation_state, 'double_jump')
        self.assertEqual(self.pc.jumps_remaining, 0)

    def test_wall_slide(self):
        # Set wall contact and falling
        self.pc.set_wall(True, False)  # wall on left
        self.pc.velocity[1] = 500.0  # falling fast
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': False})
        self.assertEqual(self.pc.state, 'wall_slide')
        self.assertEqual(self.pc.animation_state, 'wall_slide')
        self.assertLessEqual(self.pc.velocity[1], self.pc.config['wall_slide_speed'])

    def test_coyote_time(self):
        # Start on ground, then leave ground, but jump within coyote time
        self.pc.set_grounded(True)
        # Simulate leaving ground (set_grounded(False) but keep coyote time)
        self.pc.set_grounded(False)
        # Immediately press jump (within coyote time)
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': True})
        self.assertLess(self.pc.velocity[1], 0)  # should jump
        self.assertEqual(self.pc.state, 'jump')

    def test_animation_fsm(self):
        # Idle
        self.pc.set_grounded(True)
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': False})
        self.assertEqual(self.pc.animation_state, 'idle')

        # Run
        self.pc.update(self.dt, {'left': False, 'right': True, 'jump_pressed': False})
        self.assertEqual(self.pc.animation_state, 'run')

        # Jump
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': True})
        self.assertEqual(self.pc.animation_state, 'jump')

        # Fall (after jump apex)
        self.pc.velocity[1] = 100.0
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': False})
        self.assertEqual(self.pc.animation_state, 'fall')

        # Wall slide
        self.pc.set_wall(True, False)
        self.pc.velocity[1] = 500.0
        self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': False})
        self.assertEqual(self.pc.animation_state, 'wall_slide')

    def test_input_validation(self):
        with self.assertRaises(TypeError):
            self.pc.update(self.dt, 'invalid')
        with self.assertRaises(ValueError):
            self.pc.update(self.dt, {'left': False, 'right': False})  # missing jump_pressed
        with self.assertRaises(TypeError):
            self.pc.update(self.dt, {'left': False, 'right': False, 'jump_pressed': 'yes'})


if __name__ == '__main__':
    unittest.main()