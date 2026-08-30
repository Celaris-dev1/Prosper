"""Unit tests for the persistence layer."""

import os
import sqlite3
import tempfile
import unittest
from pathlib import Path

from .db import init_db, get_connection, close_db
from .crud import (
    create_player,
    get_player_by_id,
    get_player_by_username,
    update_player,
    delete_player,
    create_session,
    get_session,
    delete_session,
    update_session_activity,
    add_inventory_item,
    get_inventory,
    update_inventory_item,
    delete_inventory_item,
    set_world_state,
    get_world_state,
)


class PersistenceTestCase(unittest.TestCase):
    def setUp(self):
        # Use a temporary database file for each test
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "test.db"
        init_db(self.db_path)

    def tearDown(self):
        close_db()
        self.temp_dir.cleanup()

    def test_wal_mode_enabled(self):
        conn = get_connection(self.db_path)
        result = conn.execute("PRAGMA journal_mode;").fetchone()
        self.assertEqual(result[0], "wal")

    def test_create_and_get_player(self):
        player = create_player("alice", "hash123", "alice@example.com")
        self.assertIsNotNone(player.id)
        fetched = get_player_by_id(player.id)
        self.assertEqual(fetched.username, "alice")
        self.assertEqual(fetched.email, "alice@example.com")
        self.assertEqual(fetched.password_hash, "hash123")

    def test_duplicate_username_raises(self):
        create_player("bob", "hash1")
        with self.assertRaises(sqlite3.IntegrityError):
            create_player("bob", "hash2")

    def test_update_player(self):
        player = create_player("carol", "hash1")
        updated = update_player(player.id, email="carol@example.com")
        self.assertEqual(updated.email, "carol@example.com")
        self.assertEqual(updated.username, "carol")

    def test_delete_player(self):
        player = create_player("dave", "hash1")
        self.assertTrue(delete_player(player.id))
        self.assertIsNone(get_player_by_id(player.id))

    def test_session_lifecycle(self):
        player = create_player("eve", "hash1")
        session = create_session(player.id, ttl_seconds=60)
        self.assertIsNotNone(session.id)
        fetched = get_session(session.id)
        self.assertEqual(fetched.player_id, player.id)
        # Update activity
        updated = update_session_activity(session.id)
        self.assertIsNotNone(updated)
        self.assertTrue(delete_session(session.id))
        self.assertIsNone(get_session(session.id))

    def test_inventory_add_and_get(self):
        player = create_player("frank", "hash1")
        item = add_inventory_item(player.id, "sword", quantity=2, data='{"damage":10}')
        self.assertEqual(item.quantity, 2)
        inventory = get_inventory(player.id)
        self.assertEqual(len(inventory), 1)
        self.assertEqual(inventory[0].item_id, "sword")

    def test_inventory_increment_on_existing(self):
        player = create_player("grace", "hash1")
        add_inventory_item(player.id, "potion", quantity=1)
        add_inventory_item(player.id, "potion", quantity=3)
        inventory = get_inventory(player.id)
        self.assertEqual(len(inventory), 1)
        self.assertEqual(inventory[0].quantity, 4)

    def test_update_inventory_item(self):
        player = create_player("heidi", "hash1")
        add_inventory_item(player.id, "shield", quantity=1)
        updated = update_inventory_item(player.id, "shield", quantity=5)
        self.assertEqual(updated.quantity, 5)
        self.assertIsNone(update_inventory_item(player.id, "nonexistent", quantity=1))

    def test_delete_inventory_item(self):
        player = create_player("ivan", "hash1")
        add_inventory_item(player.id, "bow", quantity=1)
        self.assertTrue(delete_inventory_item(player.id, "bow"))
        self.assertEqual(len(get_inventory(player.id)), 0)

    def test_world_state_upsert(self):
        set_world_state("server_time", "2025-01-01T00:00:00Z")
        self.assertEqual(get_world_state("server_time"), "2025-01-01T00:00:00Z")
        set_world_state("server_time", "2025-01-02T00:00:00Z")
        self.assertEqual(get_world_state("server_time"), "2025-01-02T00:00:00Z")
        self.assertIsNone(get_world_state("missing"))


if __name__ == "__main__":
    unittest.main()