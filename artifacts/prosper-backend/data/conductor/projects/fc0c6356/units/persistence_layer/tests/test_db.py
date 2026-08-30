"""
Tests for the persistence layer.

Run with: python -m pytest tests/test_db.py
"""

import os
import tempfile
import unittest

from persistence.db import Database


class TestDatabase(unittest.TestCase):
    def setUp(self):
        # Use a temporary file to avoid polluting the repo.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        self.db = Database(self.db_path)

    def tearDown(self):
        self.db.close()
        self.temp_dir.cleanup()

    # ------------------------------------------------------------------
    # Player tests
    # ------------------------------------------------------------------
    def test_create_player(self):
        player_id = self.db.create_player("alice")
        self.assertIsInstance(player_id, int)
        player = self.db.get_player(player_id)
        self.assertEqual(player["username"], "alice")

    def test_create_duplicate_player_raises(self):
        self.db.create_player("bob")
        with self.assertRaises(Exception):
            self.db.create_player("bob")

    def test_get_player_by_username(self):
        self.db.create_player("carol")
        player = self.db.get_player_by_username("carol")
        self.assertIsNotNone(player)
        self.assertEqual(player["username"], "carol")

    def test_update_player(self):
        player_id = self.db.create_player("dave")
        self.assertTrue(self.db.update_player(player_id, last_seen="2025-01-01T00:00:00"))
        player = self.db.get_player(player_id)
        self.assertEqual(player["last_seen"], "2025-01-01T00:00:00")

    def test_delete_player(self):
        player_id = self.db.create_player("erin")
        self.assertTrue(self.db.delete_player(player_id))
        self.assertIsNone(self.db.get_player(player_id))

    # ------------------------------------------------------------------
    # Session tests
    # ------------------------------------------------------------------
    def test_create_and_get_session(self):
        player_id = self.db.create_player("frank")
        self.db.create_session("sess-1", player_id, "token123", "2025-12-31T23:59:59")
        session = self.db.get_session("sess-1")
        self.assertEqual(session["player_id"], player_id)
        self.assertEqual(session["token"], "token123")

    def test_delete_session(self):
        player_id = self.db.create_player("grace")
        self.db.create_session("sess-2", player_id, "token456", "2025-12-31T23:59:59")
        self.assertTrue(self.db.delete_session("sess-2"))
        self.assertIsNone(self.db.get_session("sess-2"))

    def test_delete_expired_sessions(self):
        player_id = self.db.create_player("heidi")
        self.db.create_session("sess-3", player_id, "token789", "2020-01-01T00:00:00")
        self.db.create_session("sess-4", player_id, "token101", "2030-01-01T00:00:00")
        deleted = self.db.delete_expired_sessions("2025-01-01T00:00:00")
        self.assertEqual(deleted, 1)
        self.assertIsNone(self.db.get_session("sess-3"))
        self.assertIsNotNone(self.db.get_session("sess-4"))

    # ------------------------------------------------------------------
    # Inventory tests
    # ------------------------------------------------------------------
    def test_add_inventory_item(self):
        player_id = self.db.create_player("ivan")
        self.db.add_inventory_item(player_id, "wood", 10)
        item = self.db.get_inventory_item(player_id, "wood")
        self.assertEqual(item["quantity"], 10)

    def test_add_inventory_item_increments(self):
        player_id = self.db.create_player("judy")
        self.db.add_inventory_item(player_id, "crystal", 5)
        self.db.add_inventory_item(player_id, "crystal", 3)
        item = self.db.get_inventory_item(player_id, "crystal")
        self.assertEqual(item["quantity"], 8)

    def test_get_inventory(self):
        player_id = self.db.create_player("karl")
        self.db.add_inventory_item(player_id, "wood", 2)
        self.db.add_inventory_item(player_id, "stone", 4)
        inventory = self.db.get_inventory(player_id)
        self.assertEqual(len(inventory), 2)

    def test_update_inventory_item(self):
        player_id = self.db.create_player("lisa")
        self.db.add_inventory_item(player_id, "wood", 10)
        self.assertTrue(self.db.update_inventory_item(player_id, "wood", 7))
        item = self.db.get_inventory_item(player_id, "wood")
        self.assertEqual(item["quantity"], 7)

    def test_delete_inventory_item(self):
        player_id = self.db.create_player("mike")
        self.db.add_inventory_item(player_id, "wood", 1)
        self.assertTrue(self.db.delete_inventory_item(player_id, "wood"))
        self.assertIsNone(self.db.get_inventory_item(player_id, "wood"))

    # ------------------------------------------------------------------
    # World state tests
    # ------------------------------------------------------------------
    def test_set_and_get_world_state(self):
        self.db.set_world_state("wave", "5")
        self.assertEqual(self.db.get_world_state("wave"), "5")

    def test_set_world_state_overwrites(self):
        self.db.set_world_state("wave", "5")
        self.db.set_world_state("wave", "6")
        self.assertEqual(self.db.get_world_state("wave"), "6")

    def test_delete_world_state(self):
        self.db.set_world_state("temp", "value")
        self.assertTrue(self.db.delete_world_state("temp"))
        self.assertIsNone(self.db.get_world_state("temp"))


if __name__ == "__main__":
    unittest.main()