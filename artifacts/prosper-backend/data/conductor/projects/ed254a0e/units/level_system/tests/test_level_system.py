import json
import tempfile
import unittest
from pathlib import Path

from level_system.tilemap import Tilemap, TilemapError
from level_system.collision import CollisionLayer
from level_system.camera import CameraBounds
from level_system.checkpoint import Checkpoint
from level_system.level import Level, LevelManager


class TestTilemap(unittest.TestCase):
    def test_load_from_dict(self):
        data = {
            "width": 2,
            "height": 2,
            "tile_size": 32,
            "tiles": [[1, 2], [3, 4]],
        }
        tm = Tilemap.from_dict(data)
        self.assertEqual(tm.width, 2)
        self.assertEqual(tm.height, 2)
        self.assertEqual(tm.get_tile(0, 0), 1)
        self.assertEqual(tm.get_tile(1, 1), 4)
        self.assertIsNone(tm.get_tile(2, 0))

    def test_load_from_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "map.json"
            data = {
                "width": 1,
                "height": 1,
                "tile_size": 16,
                "tiles": [[7]],
            }
            path.write_text(json.dumps(data))
            tm = Tilemap.from_file(path)
            self.assertEqual(tm.get_tile(0, 0), 7)

    def test_invalid_data(self):
        with self.assertRaises(TilemapError):
            Tilemap.from_dict({"width": 0, "height": 1, "tile_size": 1, "tiles": [[0]]})
        with self.assertRaises(TilemapError):
            Tilemap.from_dict({"width": 1, "height": 1, "tile_size": 1, "tiles": [[0, 1]]})

    def test_pixel_conversion(self):
        tm = Tilemap(2, 2, 32, [[0, 0], [0, 0]])
        self.assertEqual(tm.pixel_to_tile(33, 0), (1, 0))
        self.assertEqual(tm.tile_to_pixel(1, 1), (32, 32))


class TestCollisionLayer(unittest.TestCase):
    def test_solid_and_hazard(self):
        cl = CollisionLayer({1, 2}, {3})
        self.assertTrue(cl.is_solid(1))
        self.assertFalse(cl.is_solid(3))
        self.assertTrue(cl.is_hazard(3))
        cl.add_solid(4)
        self.assertTrue(cl.is_solid(4))
        cl.remove_hazard(3)
        self.assertFalse(cl.is_hazard(3))


class TestCameraBounds(unittest.TestCase):
    def test_clamp(self):
        cb = CameraBounds(0, 100, 0, 50)
        self.assertEqual(cb.clamp(-10, 20), (0, 20))
        self.assertEqual(cb.clamp(150, 60), (100, 50))
        self.assertEqual(cb.clamp(50, 25), (50, 25))

    def test_contains(self):
        cb = CameraBounds(0, 10, 0, 10)
        self.assertTrue(cb.contains(5, 5))
        self.assertFalse(cb.contains(11, 5))


class TestCheckpoint(unittest.TestCase):
    def test_activation(self):
        cp = Checkpoint("cp1", 10, 20)
        self.assertFalse(cp.is_active())
        cp.activate()
        self.assertTrue(cp.is_active())
        cp.deactivate()
        self.assertFalse(cp.is_active())


class TestLevel(unittest.TestCase):
    def setUp(self):
        self.tilemap = Tilemap(2, 2, 32, [[0, 0], [0, 0]])
        self.collision = CollisionLayer({1})
        self.camera = CameraBounds(0, 64, 0, 64)
        self.checkpoints = [Checkpoint("a", 10, 10), Checkpoint("b", 20, 20)]

    def test_level_creation(self):
        level = Level("lvl1", self.tilemap, self.collision, self.camera, self.checkpoints, "lvl2")
        self.assertEqual(level.level_id, "lvl1")
        self.assertEqual(level.next_level_id, "lvl2")
        self.assertEqual(len(level.checkpoints), 2)

    def test_checkpoint_activation(self):
        level = Level("lvl1", self.tilemap, self.collision, self.camera, self.checkpoints)
        self.assertTrue(level.activate_checkpoint("a"))
        self.assertTrue(level.get_checkpoint("a").is_active())
        self.assertFalse(level.activate_checkpoint("nonexistent"))
        level.deactivate_all_checkpoints()
        self.assertFalse(level.get_checkpoint("a").is_active())


class TestLevelManager(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmpdir.name)
        self._write_level("level1", "level2")
        self._write_level("level2", None)

    def tearDown(self):
        self.tmpdir.cleanup()

    def _write_level(self, level_id, next_id):
        data = {
            "tilemap": {
                "width": 2,
                "height": 2,
                "tile_size": 32,
                "tiles": [[0, 0], [0, 0]],
            },
            "collision": {
                "solid_tiles": [1],
                "hazard_tiles": [2],
            },
            "camera": {
                "min_x": 0,
                "max_x": 64,
                "min_y": 0,
                "max_y": 64,
            },
            "checkpoints": [
                {"id": "cp1", "x": 10, "y": 10},
            ],
            "next_level_id": next_id,
        }
        (self.dir / f"{level_id}.json").write_text(json.dumps(data))

    def test_load_and_transition(self):
        mgr = LevelManager(self.dir)
        level1 = mgr.set_current_level("level1")
        self.assertEqual(level1.level_id, "level1")
        self.assertEqual(mgr.get_current_level(), level1)
        level2 = mgr.transition_to_next()
        self.assertIsNotNone(level2)
        self.assertEqual(level2.level_id, "level2")
        self.assertIsNone(mgr.transition_to_next())

    def test_missing_level(self):
        mgr = LevelManager(self.dir)
        with self.assertRaises(TilemapError):
            mgr.load_level("nonexistent")


if __name__ == "__main__":
    unittest.main()