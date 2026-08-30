import unittest
from player_controller.camera import Camera
from player_controller.vector3 import Vector3

class TestCamera(unittest.TestCase):
    def test_smoothing_zero_snaps(self):
        cam = Camera(smoothing=0)
        cam.update(Vector3(10, 0, 0), 0.1)
        self.assertEqual(cam.position, Vector3(10, 5, 10))

    def test_smoothing_positive(self):
        cam = Camera(smoothing=1.0)
        cam.update(Vector3(10, 0, 0), 0.1)
        # Expected: initial position (0,0,0) + (desired - initial) * (1 - exp(-0.1))
        desired = Vector3(10, 5, 10)
        t = 1 - 2.718281828459045 ** (-0.1)
        expected = Vector3(0,0,0) + (desired - Vector3(0,0,0)) * t
        self.assertAlmostEqual(cam.position.x, expected.x, places=5)
        self.assertAlmostEqual(cam.position.y, expected.y, places=5)
        self.assertAlmostEqual(cam.position.z, expected.z, places=5)

if __name__ == "__main__":
    unittest.main()