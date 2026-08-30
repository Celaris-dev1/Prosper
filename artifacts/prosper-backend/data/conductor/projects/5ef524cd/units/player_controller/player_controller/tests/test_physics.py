import unittest
from player_controller.physics import Physics
from player_controller.vector3 import Vector3

class TestPhysics(unittest.TestCase):
    def test_clamp_inside(self):
        phys = Physics(world_size=Vector3(100, 100, 100))
        pos = Vector3(10, 20, 30)
        self.assertEqual(phys.clamp_position(pos), pos)

    def test_clamp_outside(self):
        phys = Physics(world_size=Vector3(100, 100, 100))
        pos = Vector3(200, -200, 0)
        clamped = phys.clamp_position(pos)
        self.assertEqual(clamped, Vector3(50, -50, 0))

if __name__ == "__main__":
    unittest.main()