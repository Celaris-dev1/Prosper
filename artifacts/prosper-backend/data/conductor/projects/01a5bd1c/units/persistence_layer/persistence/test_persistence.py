"""Unit tests for the persistence layer."""

import sqlite3
import unittest
from datetime import datetime, timedelta

from .db import get_connection, init_db, close_connection
from .crud import (
    create_player,
    get_player_by_id,
    get_player_by_username,
    update_player,
    delete_player,
    create_session,
    get_session_by_id,
    get_session_by_token,
    delete_session,
    delete_expired_sessions,
    add_item_to_inventory,
    get_inventory,
    update_inventory_quantity,
    remove_item_from_inventory,
    set_world_state,
    get_world_state,
    delete_world_state,
)


class TestPersistence(unittest.TestCase):
    def setUp(self):
        self.conn = get_connection(":memory:")
        init_db(self.conn)

    def tearDown(self):
        close_connection(self.conn)

    def test_player_crud(self):
        # Create
        pid = create_player(self.conn, "alice", "hash123", "alice@example.com")
        self.assertIsInstance(pid, int)
        player = get_player_by_id(self.conn, pid)
        self.assertEqual(player["username"], "alice")
        self.assertEqual(player["email"], "alice@example.com")

        # Get by username
        player2 = get_player_by_username(self.conn, "alice")
        self.assertEqual(player2["id"], pid)

        # Update
        self.assertTrue(update_player(self.conn, pid, last_login="2025-01-01 00:00:00"))
        updated = get_player_by_id(self.conn, pid)
        self.assertEqual(updated["last_login"], "2025-01-01 00:00:00")

        # Delete
        self.assertTrue(delete_player(self.conn, pid))
        self.assertIsNone(get_player_by_id(self.conn, pid))

    def test_duplicate_username_raises(self):
        create_player(self.conn, "bob", "hash")
        with self.assertRaises(sqlite3.IntegrityError):
            create_player(self.conn, "bob", "otherhash")

    def test_session_crud_and_expiry(self):
        pid = create_player(self.conn, "carol", "hash")
        session_id = "sess-1"
        token = "tok-123"
        expires = (datetime.now() + timedelta(hours=1)).isoformat()
        create_session(self.conn, session_id, pid, token, expires)

        sess = get_session_by_id(self.conn, session_id)
        self.assertEqual(sess["player_id"], pid)
        self.assertEqual(get_session_by_token(self.conn, token)["id"], session_id)

        # Delete
        self.assertTrue(delete_session(self.conn, session_id))
        self.assertIsNone(get_session_by_id(self.conn, session_id))

        # Expired sessions
        create_session(self.conn, "sess-2", pid, "tok-2", "2000-01-01T00:00:00")
        self.assertEqual(delete_expired_sessions(self.conn, "2025-01-01T00:00:00"), 1)

    def test_inventory_crud(self):
        pid = create_player(self.conn, "dave", "hash")
        add_item_to_inventory(self.conn, pid, "sword", 2)
        add_item_to_inventory(self.conn, pid, "sword", 3)  # increments
        inv = get_inventory(self.conn, pid)
        self.assertEqual(len(inv), 1)
        self.assertEqual(inv[0]["quantity"], 5)

        self.assertTrue(update_inventory_quantity(self.conn, pid, "sword", 1))
        inv = get_inventory(self.conn, pid)
        self.assertEqual(inv[0]["quantity"], 1)

        self.assertTrue(remove_item_from_inventory(self.conn, pid, "sword"))
        self.assertEqual(get_inventory(self.conn, pid), [])

    def test_world_state(self):
        set_world_state(self.conn, "weather", "sunny")
        self.assertEqual(get_world_state(self.conn, "weather"), "sunny")
        set_world_state(self.conn, "weather", "rainy")
        self.assertEqual(get_world_state(self.conn, "weather"), "rainy")
        self.assertTrue(delete_world_state(self.conn, "weather"))
        self.assertIsNone(get_world_state(self.conn, "weather"))

    def test_foreign_key_cascade(self):
        pid = create_player(self.conn, "eve", "hash")
        create_session(self.conn, "sess-3", pid, "tok-3", "2025-12-31T00:00:00")
        add_item_to_inventory(self.conn, pid, "potion", 1)
        delete_player(self.conn, pid)
        self.assertIsNone(get_session_by_id(self.conn, "sess-3"))
        self.assertEqual(get_inventory(self.conn, pid), [])


if __name__ == "__main__":
    unittest.main()