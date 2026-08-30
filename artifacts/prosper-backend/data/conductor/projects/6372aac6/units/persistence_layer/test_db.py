"""
Unit tests for the Celaris persistence layer.
"""

import sqlite3
import unittest
from db import Database


class TestDatabase(unittest.TestCase):
    def setUp(self):
        self.db = Database(":memory:")

    def tearDown(self):
        self.db.close()

    def test_wal_mode_enabled(self):
        row = self.db.query_one("PRAGMA journal_mode;")
        self.assertEqual(row[0], "wal")

    def test_foreign_keys_enabled(self):
        row = self.db.query_one("PRAGMA foreign_keys;")
        self.assertEqual(row[0], 1)

    def test_create_player(self):
        player_id = self.db.create_player("alice")
        self.assertIsInstance(player_id, int)
        player = self.db.get_player(player_id)
        self.assertEqual(player["username"], "alice")

    def test_create_player_duplicate_username_raises(self):
        self.db.create_player("bob")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.create_player("bob")

    def test_get_player_by_username(self):
        self.db.create_player("carol")
        player = self.db.get_player_by_username("carol")
        self.assertIsNotNone(player)
        self.assertEqual(player["username"], "carol")

    def test_update_player(self):
        player_id = self.db.create_player("dave")
        self.assertTrue(self.db.update_player(player_id, "david"))
        player = self.db.get_player(player_id)
        self.assertEqual(player["username"], "david")

    def test_delete_player(self):
        player_id = self.db.create_player("eve")
        self.assertTrue(self.db.delete_player(player_id))
        self.assertIsNone(self.db.get_player(player_id))

    def test_session_crud(self):
        player_id = self.db.create_player("frank")
        session_id = "sess-123"
        self.db.create_session(session_id, player_id, "token123", "2030-01-01 00:00:00")
        session = self.db.get_session(session_id)
        self.assertEqual(session["player_id"], player_id)
        self.assertEqual(session["token"], "token123")

        self.assertTrue(self.db.update_session_token(session_id, "newtoken"))
        session = self.db.get_session(session_id)
        self.assertEqual(session["token"], "newtoken")

        self.assertTrue(self.db.delete_session(session_id))
        self.assertIsNone(self.db.get_session(session_id))

    def test_session_foreign_key_cascade(self):
        player_id = self.db.create_player("grace")
        self.db.create_session("sess-456", player_id, "token", "2030-01-01 00:00:00")
        self.db.delete_player(player_id)
        self.assertIsNone(self.db.get_session("sess-456"))

    def test_inventory_crud(self):
        player_id = self.db.create_player("heidi")
        item_id = self.db.create_inventory_item(player_id, "laser", 10)
        self.assertIsInstance(item_id, int)
        items = self.db.get_inventory(player_id)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["item_type"], "laser")
        self.assertEqual(items[0]["quantity"], 10)

        self.assertTrue(self.db.update_inventory_quantity(player_id, "laser", 15))
        item = self.db.get_inventory_item(player_id, "laser")
        self.assertEqual(item["quantity"], 15)

        self.assertTrue(self.db.delete_inventory_item(player_id, "laser"))
        self.assertEqual(self.db.get_inventory(player_id), [])

    def test_inventory_unique_constraint(self):
        player_id = self.db.create_player("ivan")
        self.db.create_inventory_item(player_id, "shield", 1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.create_inventory_item(player_id, "shield", 2)

    def test_world_state_upsert(self):
        self.db.set_world_state("server_time", "2025-01-01T00:00:00Z")
        self.assertEqual(
            self.db.get_world_state("server_time"), "2025-01-01T00:00:00Z"
        )
        self.db.set_world_state("server_time", "2025-01-02T00:00:00Z")
        self.assertEqual(
            self.db.get_world_state("server_time"), "2025-01-02T00:00:00Z"
        )
        self.assertTrue(self.db.delete_world_state("server_time"))
        self.assertIsNone(self.db.get_world_state("server_time"))

    def test_transaction_rollback(self):
        player_id = self.db.create_player("judy")
        with self.assertRaises(ValueError):
            with self.db.transaction():
                self.db.create_player("karl")
                raise ValueError("force rollback")
        # karl should not exist
        self.assertIsNone(self.db.get_player_by_username("karl"))
        # judy should still exist
        self.assertIsNotNone(self.db.get_player(player_id))

    def test_invalid_inputs_raise(self):
        with self.assertRaises(ValueError):
            self.db.create_player("")
        with self.assertRaises(ValueError):
            self.db.create_player(123)
        with self.assertRaises(ValueError):
            self.db.create_inventory_item(1, "", 5)
        with self.assertRaises(ValueError):
            self.db.create_inventory_item(1, "item", -1)


if __name__ == "__main__":
    unittest.main()