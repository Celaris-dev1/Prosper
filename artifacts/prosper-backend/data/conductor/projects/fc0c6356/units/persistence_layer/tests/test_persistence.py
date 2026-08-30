"""
Unit tests for the persistence layer.
Run with: python -m unittest tests/test_persistence.py
"""
import os
import tempfile
import unittest
import sqlite3

from persistence.db import get_connection, init_db
from persistence import crud


class TestPersistence(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        self.conn = get_connection(self.db_path)
        init_db(self.conn)

    def tearDown(self):
        self.conn.close()
        self.temp_dir.cleanup()

    # Player tests
    def test_create_player(self):
        pid = crud.create_player(self.conn, "Alice")
        self.assertIsInstance(pid, int)
        player = crud.get_player(self.conn, pid)
        self.assertEqual(player["username"], "Alice")

    def test_create_duplicate_player_raises(self):
        crud.create_player(self.conn, "Bob")
        with self.assertRaises(sqlite3.IntegrityError):
            crud.create_player(self.conn, "Bob")

    def test_get_player_by_username(self):
        pid = crud.create_player(self.conn, "Carol")
        player = crud.get_player_by_username(self.conn, "Carol")
        self.assertEqual(player["id"], pid)

    def test_update_player_username(self):
        pid = crud.create_player(self.conn, "Dave")
        self.assertTrue(crud.update_player_username(self.conn, pid, "David"))
        self.assertEqual(crud.get_player(self.conn, pid)["username"], "David")

    def test_delete_player(self):
        pid = crud.create_player(self.conn, "Eve")
        self.assertTrue(crud.delete_player(self.conn, pid))
        self.assertIsNone(crud.get_player(self.conn, pid))

    # Session tests
    def test_create_and_get_session(self):
        pid = crud.create_player(self.conn, "Frank")
        sid = crud.create_session(self.conn, pid, "token123", ttl_hours=1)
        session = crud.get_session(self.conn, "token123")
        self.assertEqual(session["player_id"], pid)
        self.assertEqual(session["id"], sid)

    def test_get_expired_session_returns_none(self):
        pid = crud.create_player(self.conn, "Grace")
        crud.create_session(self.conn, pid, "expired", ttl_hours=0)  # ttl_hours must be >0, so use negative? We'll test with past expiry manually.
        # Insert a session with past expiry directly
        self.conn.execute(
            "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
            (pid, "expired", "2000-01-01T00:00:00")
        )
        self.conn.commit()
        self.assertIsNone(crud.get_session(self.conn, "expired"))

    def test_delete_session(self):
        pid = crud.create_player(self.conn, "Heidi")
        crud.create_session(self.conn, pid, "tok", ttl_hours=1)
        self.assertTrue(crud.delete_session(self.conn, "tok"))
        self.assertIsNone(crud.get_session(self.conn, "tok"))

    def test_delete_expired_sessions(self):
        pid = crud.create_player(self.conn, "Ivan")
        crud.create_session(self.conn, pid, "valid", ttl_hours=1)
        self.conn.execute(
            "INSERT INTO sessions (player_id, token, expires_at) VALUES (?, ?, ?)",
            (pid, "old", "2000-01-01T00:00:00")
        )
        self.conn.commit()
        deleted = crud.delete_expired_sessions(self.conn)
        self.assertEqual(deleted, 1)
        self.assertIsNotNone(crud.get_session(self.conn, "valid"))

    # Inventory tests
    def test_add_inventory_item(self):
        pid = crud.create_player(self.conn, "Judy")
        self.assertTrue(crud.add_inventory_item(self.conn, pid, "wood", 5))
        item = crud.get_inventory_item(self.conn, pid, "wood")
        self.assertEqual(item["quantity"], 5)

    def test_add_inventory_item_increments(self):
        pid = crud.create_player(self.conn, "Mallory")
        crud.add_inventory_item(self.conn, pid, "stone", 2)
        crud.add_inventory_item(self.conn, pid, "stone", 3)
        item = crud.get_inventory_item(self.conn, pid, "stone")
        self.assertEqual(item["quantity"], 5)

    def test_update_inventory_item(self):
        pid = crud.create_player(self.conn, "Oscar")
        crud.add_inventory_item(self.conn, pid, "iron", 1)
        self.assertTrue(crud.update_inventory_item(self.conn, pid, "iron", 10))
        self.assertEqual(crud.get_inventory_item(self.conn, pid, "iron")["quantity"], 10)

    def test_remove_inventory_item(self):
        pid = crud.create_player(self.conn, "Peggy")
        crud.add_inventory_item(self.conn, pid, "gold", 1)
        self.assertTrue(crud.remove_inventory_item(self.conn, pid, "gold"))
        self.assertIsNone(crud.get_inventory_item(self.conn, pid, "gold"))

    # World state tests
    def test_set_and_get_world_state(self):
        self.assertTrue(crud.set_world_state(self.conn, "wave", "5"))
        state = crud.get_world_state(self.conn, "wave")
        self.assertEqual(state["value"], "5")

    def test_set_world_state_updates(self):
        crud.set_world_state(self.conn, "score", "100")
        crud.set_world_state(self.conn, "score", "200")
        state = crud.get_world_state(self.conn, "score")
        self.assertEqual(state["value"], "200")

    def test_delete_world_state(self):
        crud.set_world_state(self.conn, "temp", "x")
        self.assertTrue(crud.delete_world_state(self.conn, "temp"))
        self.assertIsNone(crud.get_world_state(self.conn, "temp"))


if __name__ == "__main__":
    unittest.main()