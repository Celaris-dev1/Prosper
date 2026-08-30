import unittest
from matchmaking.models import Faction, Player, World
from matchmaking.service import MatchmakingService


class TestMatchmakingService(unittest.TestCase):
    def setUp(self):
        self.service = MatchmakingService()
        self.world_a = World(
            world_id="w1",
            name="World A",
            region="us-east",
            max_players=2,
            faction=Faction.ALLIANCE,
        )
        self.world_b = World(
            world_id="w2",
            name="World B",
            region="us-east",
            max_players=2,
            faction=Faction.HORDE,
        )
        self.service.register_world(self.world_a)
        self.service.register_world(self.world_b)

    def test_enqueue_and_status(self):
        player = Player(
            player_id="p1",
            name="Alice",
            faction=Faction.ALLIANCE,
            level=10,
        )
        req = self.service.enqueue(player)
        self.assertEqual(req.status.value, "pending")
        status = self.service.get_status(req.request_id)
        self.assertIsNotNone(status)
        self.assertEqual(status.status.value, "pending")

    def test_match_assigns_correct_faction(self):
        player = Player(
            player_id="p1",
            name="Alice",
            faction=Faction.ALLIANCE,
            level=10,
        )
        req = self.service.enqueue(player)
        results = self.service.match()
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].status.value, "matched")
        self.assertEqual(results[0].world_id, "w1")

    def test_match_fails_when_no_world(self):
        player = Player(
            player_id="p2",
            name="Bob",
            faction=Faction.NEUTRAL,
            level=10,
        )
        req = self.service.enqueue(player)
        results = self.service.match()
        self.assertEqual(results[0].status.value, "failed")

    def test_cancel_pending(self):
        player = Player(
            player_id="p3",
            name="Carol",
            faction=Faction.HORDE,
            level=20,
        )
        req = self.service.enqueue(player)
        self.assertTrue(self.service.cancel(req.request_id))
        status = self.service.get_status(req.request_id)
        self.assertEqual(status.status.value, "cancelled")

    def test_rate_limit(self):
        client_ip = "1.2.3.4"
        for _ in range(10):
            self.assertTrue(self.service.check_rate_limit(client_ip))
        self.assertFalse(self.service.check_rate_limit(client_ip))


if __name__ == "__main__":
    unittest.main()