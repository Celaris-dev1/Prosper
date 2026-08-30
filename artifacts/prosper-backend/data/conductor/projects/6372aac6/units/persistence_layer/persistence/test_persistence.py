"""Unit tests for the persistence layer."""

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from .db import get_connection, init_db
from . import crud

class TestPersistence(unittest.TestCase):
    def setUp(self):
        # Create a temporary database file for each test
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        init_db(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_init_db_creates_tables(self):
        conn = get_connection(self.db_path)
        tables = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
        table_names = {row["name"] for row in tables}
        self.assertIn("players", table_names)
        self.assertIn("sessions", table_names)
        self.assertIn("inventory", table_names)
        self.assertIn("world_state", table_names)
        conn.close()

    def test_wal_mode_enabled(self):
        conn = get_connection(self.db_path)
        journal_mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        self.assertEqual(journal_mode, "wal")
        conn.close()

    def test_foreign_keys_enabled(self):
        conn = get_connection(self.db_path)
        fk = conn.execute("PRAGMA foreign_keys;").fetchone()[0]
        self.assertEqual(fk, 1)
        conn.close()

    def test_player_crud(self):
        # Create
        player_id = crud.create_player("alice", "alice@example.com", "hash123", self.db_path)
        self.assertIsInstance(player_id, int)

        # Read
        player = crud.get_player_by_id(player_id, self.db_path)
        self.assertIsNotNone(player)
        self.assertEqual(player["username"], "alice")
        self.assertEqual(player["email"], "alice@example.com")

        # Update
        updated = crud.update_player(player_id, self.db_path, last_login="2025-01-01T00:00:00")
        self.assertTrue(updated)
        player = crud.get_player_by_id(player_id, self.db_path)
        self.assertEqual(player["last_login"], "2025-01-01T00:00:00")

        # Delete
        deleted = crud.delete_player(player_id, self.db_path)
        self.assertTrue(deleted)
        self.assertIsNone(crud.get_player_by_id(player_id, self.db_path))

    def test_session_crud(self):
        player_id = crud.create_player("bob", "bob@example.com", "hash456", self.db_path)
        session = crud.create_session(player_id, ttl_seconds=60, db_path=self.db_path)
        self.assertIn("id", session)
        self.assertIn("token", session)

        fetched = crud.get_session_by_token(session["token"], self.db_path)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched["player_id"], player_id)

        # Delete
        deleted = crud.delete_session(session["id"], self.db_path)
        self.assertTrue(deleted)
        self.assertIsNone(crud.get_session_by_token(session["token"], self.db_path))

    def test_expired_session_cleaned(self):
        player_id = crud.create_player("carol", "carol@example.com", "hash789", self.db_path)
        session = crud.create_session(player_id, ttl_seconds=-1, db_path=self.db_path)  # already expired
        fetched = crud.get_session_by_token(session["token"], self.db_path)
        self.assertIsNone(fetched)
        # Ensure it was deleted
        with get_connection(self.db_path) as conn:
            count = conn.execute("SELECT COUNT(*) FROM sessions WHERE id = ?", (session["id"],)).fetchone()[0]
        self.assertEqual(count, 0)

    def test_inventory_crud(self):
        player_id = crud.create_player("dave", "dave@example.com", "hash101", self.db_path)
        inv_id = crud.add_inventory_item(player_id, "laser", quantity=5, metadata="{}", db_path=self.db_path)
        self.assertIsInstance(inv_id, int)

        items = crud.get_inventory(player_id, self.db_path)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["item_type"], "laser")
        self.assertEqual(items[0]["quantity"], 5)

        # Increment existing
        inv_id2 = crud.add_inventory_item(player_id, "laser", quantity=3, db_path=self.db_path)
        self.assertEqual(inv_id, inv_id2)
        items = crud.get_inventory(player_id, self.db_path)
        self.assertEqual(items[0]["quantity"], 8)

        # Update
        updated = crud.update_inventory_item(inv_id, quantity=10, metadata='{"level":2}', db_path=self.db_path)
        self.assertTrue(updated)
        items = crud.get_inventory(player_id, self.db_path)
        self.assertEqual(items[0]["quantity"], 10)
        self.assertEqual(items[0]["metadata"], '{"level":2}')

        # Delete
        deleted = crud.delete_inventory_item(inv_id, self.db_path)
        self.assertTrue(deleted)
        items = crud.get_inventory(player_id, self.db_path)
        self.assertEqual(len(items), 0)

    def test_world_state_crud(self):
        crud.set_world_state("galaxy", "Andromeda", self.db_path)
        self.assertEqual(crud.get_world_state("galaxy", self.db_path), "Andromeda")

        # Upsert
        crud.set_world_state("galaxy", "Milky Way", self.db_path)
        self.assertEqual(crud.get_world_state("galaxy", self.db_path), "Milky Way")

        # Delete
        deleted = crud.delete_world_state("galaxy", self.db_path)
        self.assertTrue(deleted)
        self.assertIsNone(crud.get_world_state("galaxy", self.db_path))

    def test_cascade_delete_player(self):
        player_id = crud.create_player("eve", "eve@example.com", "hash202", self.db_path)
        crud.create_session(player_id, db_path=self.db_path)
        crud.add_inventory_item(player_id, "shield", db_path=self.db_path)
        crud.delete_player(player_id, self.db_path)

        with get_connection(self.db_path) as conn:
            session_count = conn.execute("SELECT COUNT(*) FROM sessions WHERE player_id = ?", (player_id,)).fetchone()[0]
            inv_count = conn.execute("SELECT COUNT(*) FROM inventory WHERE player_id = ?", (player_id,)).fetchone()[0]
        self.assertEqual(session_count, 0)
        self.assertEqual(inv_count, 0)

if __name__ == "__main__":
    unittest.main()