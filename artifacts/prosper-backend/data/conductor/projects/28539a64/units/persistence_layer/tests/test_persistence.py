import os
import tempfile
import unittest
import sqlite3

# Set DB_PATH to a temporary file before importing the package
temp_dir = tempfile.mkdtemp()
os.environ["DB_PATH"] = os.path.join(temp_dir, "test.db")

from persistence import (
    init_db, get_db, close_db,
    create_player, get_player_by_id, get_player_by_username, update_player, delete_player,
    create_session, get_session, delete_session, delete_expired_sessions,
    add_item_to_inventory, get_inventory, update_inventory_item, remove_inventory_item,
    set_world_state, get_world_state, delete_world_state
)

class TestPersistence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        init_db()

    def setUp(self):
        # Clean tables before each test
        conn = get_db()
        try:
            conn.execute("DELETE FROM sessions")
            conn.execute("DELETE FROM inventory")
            conn.execute("DELETE FROM players")
            conn.execute("DELETE FROM world_state")
            conn.commit()
        finally:
            close_db(conn)

    def test_wal_mode_enabled(self):
        conn = get_db()
        try:
            row = conn.execute("PRAGMA journal_mode").fetchone()
            self.assertEqual(row[0].lower(), "wal")
        finally:
            close_db(conn)

    def test_player_crud(self):
        pid = create_player("alice", "hash1")
        self.assertIsNotNone(pid)
        player = get_player_by_id(pid)
        self.assertEqual(player["username"], "alice")
        self.assertEqual(player["password_hash"], "hash1")
        self.assertIsNotNone(player["created_at"])

        # Update
        self.assertTrue(update_player(pid, username="alice2"))
        player = get_player_by_id(pid)
        self.assertEqual(player["username"], "alice2")
        self.assertFalse(update_player(pid))  # no fields -> False

        # Get by username
        player = get_player_by_username("alice2")
        self.assertEqual(player["id"], pid)

        # Delete
        self.assertTrue(delete_player(pid))
        self.assertIsNone(get_player_by_id(pid))

    def test_session_crud_and_expiry(self):
        pid = create_player("bob", "hash2")
        session_id = "sess123"
        expires_at = "2099-01-01 00:00:00"
        create_session(session_id, pid, expires_at)
        session = get_session(session_id)
        self.assertEqual(session["player_id"], pid)
        self.assertEqual(session["expires_at"], expires_at)

        # Delete session
        self.assertTrue(delete_session(session_id))
        self.assertIsNone(get_session(session_id))

        # Expired session cleanup
        create_session("expired", pid, "2000-01-01 00:00:00")
        deleted = delete_expired_sessions()
        self.assertEqual(deleted, 1)
        self.assertIsNone(get_session("expired"))

    def test_inventory_crud(self):
        pid = create_player("carol", "hash3")
        add_item_to_inventory(pid, "sword", 1)
        add_item_to_inventory(pid, "potion", 5)
        inv = get_inventory(pid)
        self.assertEqual(len(inv), 2)
        potion = next(i for i in inv if i["item_id"] == "potion")
        self.assertEqual(potion["quantity"], 5)

        # Upsert adds quantity
        add_item_to_inventory(pid, "potion", 3)
        inv = get_inventory(pid)
        potion = next(i for i in inv if i["item_id"] == "potion")
        self.assertEqual(potion["quantity"], 8)

        # Update quantity
        self.assertTrue(update_inventory_item(pid, "potion", 2))
        inv = get_inventory(pid)
        potion = next(i for i in inv if i["item_id"] == "potion")
        self.assertEqual(potion["quantity"], 2)

        # Remove
        self.assertTrue(remove_inventory_item(pid, "sword"))
        inv = get_inventory(pid)
        self.assertEqual(len(inv), 1)

    def test_world_state_crud(self):
        set_world_state("weather", "sunny")
        self.assertEqual(get_world_state("weather"), "sunny")
        set_world_state("weather", "rainy")
        self.assertEqual(get_world_state("weather"), "rainy")
        self.assertTrue(delete_world_state("weather"))
        self.assertIsNone(get_world_state("weather"))

if __name__ == "__main__":
    unittest.main()