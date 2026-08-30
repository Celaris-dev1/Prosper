import unittest
from player_controller.player_controller import PlayerController
from player_controller.vector3 import Vector3

class TestPlayerController(unittest.TestCase):
    def test_update_moves_player(self):
        pc = PlayerController()
        pc.set_key("forward", True)
        pc.update(0.1)
        self.assertNotEqual(pc.player.position, Vector3())

    def test_camera_follows_player(self):
        pc = PlayerController()
        pc.set_key("right", True)
        for _ in range(10):
            pc.update(0.1)
        self.assertGreater(pc.camera.position.x, 0)

if __name__ == "__main__":
    unittest.main()