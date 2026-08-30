import unittest
from player_controller.input_handler import InputHandler
from player_controller.vector3 import Vector3

class TestInputHandler(unittest.TestCase):
    def setUp(self):
        self.handler = InputHandler()

    def test_no_input_zero_direction(self):
        self.assertEqual(self.handler.get_direction(), Vector3())

    def test_forward_only(self):
        self.handler.set_key("forward", True)
        self.assertEqual(self.handler.get_direction(), Vector3(0, 0, -1))

    def test_forward_and_right(self):
        self.handler.set_key("forward", True)
        self.handler.set_key("right", True)
        direction = self.handler.get_direction()
        self.assertAlmostEqual(direction.x, 0.7071, places=3)
        self.assertAlmostEqual(direction.z, -0.7071, places=3)

    def test_invalid_key_raises(self):
        with self.assertRaises(ValueError):
            self.handler.set_key("invalid", True)

if __name__ == "__main__":
    unittest.main()