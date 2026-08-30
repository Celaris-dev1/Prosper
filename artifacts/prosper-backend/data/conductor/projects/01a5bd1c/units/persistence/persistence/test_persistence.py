"""Unit tests for the persistence layer."""
import unittest
import tempfile
import os

from .database import Database
from .models import Player, World, ChatMessage


class TestPersistence(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.temp_dir.name, "test.db")
        self.db = Database(self.db_path)

    def tearDown(self):
        self.db.close()
        self.temp_dir.cleanup()

    def test_player_crud(self):
        # Create
        player = self.db.create_player("alice", "hash123", "Red")
        self.assertIsNotNone(player.id)
        self.assertEqual(player.username, "alice")
        self.assertEqual(player.faction, "Red")
        self.assertEqual(player.gold, 0)

        # Read
        fetched = self.db.get_player(player.id)
        self.assertEqual(fetched, player)

        # Update
        player.gold = 100
        player.x = 10.5
        self.assertTrue(self.db.update_player(player))
        updated = self.db.get_player(player.id)
        self.assertEqual(updated.gold, 100)
        self.assertEqual(updated.x, 10.5)

        # Delete
        self.assertTrue(self.db.delete_player(player.id))
        self.assertIsNone(self.db.get_player(player.id))

    def test_duplicate_player_raises(self):
        self.db.create_player("bob", "hash")
        with self.assertRaises(ValueError):
            self.db.create_player("bob", "hash2")

    def test_world_crud(self):
        world = self.db.create_world("World1", 50)
        self.assertIsNotNone(world.id)
        self.assertEqual(world.name, "World1")
        self.assertEqual(world.max_players, 50)

        fetched = self.db.get_world(world.id)
        self.assertEqual(fetched, world)

        world.max_players = 75
        self.assertTrue(self.db.update_world(world))
        updated = self.db.get_world(world.id)
        self.assertEqual(updated.max_players, 75)

        self.assertTrue(self.db.delete_world(world.id))
        self.assertIsNone(self.db.get_world(world.id))

    def test_chat_messages(self):
        player = self.db.create_player("carol", "hash")
        world = self.db.create_world("World2")

        msg1 = self.db.add_chat_message(world.id, player.id, "Hello")
        msg2 = self.db.add_chat_message(world.id, player.id, "World")

        self.assertIsNotNone(msg1.id)
        self.assertEqual(msg1.message, "Hello")

        messages = self.db.get_chat_messages(world.id)
        self.assertEqual(len(messages), 2)
        # Ordered by timestamp DESC, so msg2 first
        self.assertEqual(messages[0].message, "World")
        self.assertEqual(messages[1].message, "Hello")

        # Test limit/offset
        messages_page = self.db.get_chat_messages(world.id, limit=1, offset=1)
        self.assertEqual(len(messages_page), 1)
        self.assertEqual(messages_page[0].message, "Hello")

    def test_foreign_key_cascade(self):
        player = self.db.create_player("dave", "hash")
        world = self.db.create_world("World3")
        self.db.add_chat_message(world.id, player.id, "test")

        self.db.delete_world(world.id)
        # Chat messages should be gone
        messages = self.db.get_chat_messages(world.id)
        self.assertEqual(len(messages), 0)

    def test_invalid_inputs(self):
        with self.assertRaises(ValueError):
            self.db.create_player("", "hash")
        with self.assertRaises(ValueError):
            self.db.create_world("", 10)
        with self.assertRaises(ValueError):
            self.db.create_world("World", 0)
        with self.assertRaises(ValueError):
            self.db.add_chat_message(1, 1, "")


if __name__ == "__main__":
    unittest.main()