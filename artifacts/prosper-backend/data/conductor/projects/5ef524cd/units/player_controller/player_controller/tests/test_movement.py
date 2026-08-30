import unittest
from player_controller.movement import Movement
from player_controller.vector3 import Vector3

class TestMovement(unittest.TestCase):
    def setUp(self):
        self.movement = Movement(acceleration=10, max_speed=50, drag=0.1)

    def test_initial_state(self):
        self.assertEqual(self.movement.position, Vector3())
        self.assertEqual(self.movement.velocity, Vector3())

    def test_acceleration(self):
        direction = Vector3(1, 0, 0)
        self.movement.update(direction, 0.1)
        self.assertAlmostEqual(self.movement.velocity.x, 1.0, places=5)
        self.assertAlmostEqual(self.movement.position.x, 0.1, places=5)

    def test_max_speed(self):
        direction = Vector3(1, 0, 0)
        for _ in range(100):
            self.movement.update(direction, 0.1)
        self.assertAlmostEqual(self.movement.velocity.magnitude(), 50.0, places=5)

    def test_drag_when_no_input(self):
        self.movement.velocity = Vector3(10, 0, 0)
        self.movement.update(Vector3(), 0.1)
        self.assertAlmostEqual(self.movement.velocity.x, 9.9, places=5)

if __name__ == "__main__":
    unittest.main()