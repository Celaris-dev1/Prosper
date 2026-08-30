import json
import uuid
from typing import List, Optional, Tuple
from .redis_client import get_redis
from .config import settings

class Matchmaker:
    def __init__(self, redis_client=None):
        self.redis = redis_client or get_redis()

    def join_queue(self, player_id: str, region: str, elo: int, party_id: Optional[str] = None) -> bool:
        """Add player to the queue for the given region."""
        # Store player data
        player_key = f"player:{player_id}"
        self.redis.hset(player_key, mapping={
            "region": region,
            "elo": elo,
            "party_id": party_id or "",
            "in_queue": "1"
        })
        # Add to region queue (sorted set by ELO)
        queue_key = f"queue:{region}"
        self.redis.zadd(queue_key, {player_id: elo})
        return True

    def leave_queue(self, player_id: str) -> bool:
        """Remove player from all queues."""
        player_key = f"player:{player_id}"
        if not self.redis.exists(player_key):
            return False
        region = self.redis.hget(player_key, "region")
        if region:
            queue_key = f"queue:{region}"
            self.redis.zrem(queue_key, player_id)
        self.redis.hset(player_key, "in_queue", "0")
        return True

    def get_queue_status(self, player_id: str) -> Optional[dict]:
        player_key = f"player:{player_id}"
        if not self.redis.exists(player_key):
            return None
        data = self.redis.hgetall(player_key)
        return {
            "player_id": player_id,
            "in_queue": data.get("in_queue") == "1",
            "region": data.get("region"),
            "elo": int(data.get("elo", 0)),
            "party_id": data.get("party_id") or None
        }

    def find_matches(self) -> List[dict]:
        """Attempt to form matches from the queue."""
        matches = []
        # Get all regions with players
        regions = set()
        for key in self.redis.scan_iter("queue:*"):
            region = key.split(":", 1)[1]
            regions.add(region)

        for region in regions:
            queue_key = f"queue:{region}"
            # Get all players sorted by ELO
            players = self.redis.zrange(queue_key, 0, -1, withscores=True)
            if len(players) < settings.match_size:
                continue

            # Sort by ELO (already sorted)
            # Greedy pairing: take consecutive players if ELO diff <= tolerance
            used = set()
            for i in range(len(players) - 1):
                if i in used:
                    continue
                p1_id, p1_elo = players[i]
                for j in range(i+1, len(players)):
                    if j in used:
                        continue
                    p2_id, p2_elo = players[j]
                    if abs(p1_elo - p2_elo) <= settings.elo_tolerance:
                        # Form a match
                        match_id = str(uuid.uuid4())
                        match_key = f"match:{match_id}"
                        self.redis.hset(match_key, mapping={
                            "players": json.dumps([p1_id, p2_id]),
                            "region": region,
                            "status": "pending"
                        })
                        # Remove players from queue
                        self.redis.zrem(queue_key, p1_id, p2_id)
                        self.redis.hset(f"player:{p1_id}", "in_queue", "0")
                        self.redis.hset(f"player:{p2_id}", "in_queue", "0")
                        matches.append({
                            "match_id": match_id,
                            "players": [p1_id, p2_id],
                            "region": region
                        })
                        used.add(i)
                        used.add(j)
                        break
        return matches

    def update_elo(self, player1_id: str, player2_id: str, result: float) -> Tuple[int, int]:
        """
        Update ELO ratings after a match.
        result: 1.0 if player1 wins, 0.0 if player2 wins, 0.5 for draw.
        Returns new ELOs.
        """
        p1_key = f"player:{player1_id}"
        p2_key = f"player:{player2_id}"
        if not self.redis.exists(p1_key) or not self.redis.exists(p2_key):
            raise ValueError("Both players must exist")

        elo1 = int(self.redis.hget(p1_key, "elo"))
        elo2 = int(self.redis.hget(p2_key, "elo"))

        expected1 = 1 / (1 + 10 ** ((elo2 - elo1) / 400))
        expected2 = 1 - expected1

        new_elo1 = elo1 + settings.elo_k_factor * (result - expected1)
        new_elo2 = elo2 + settings.elo_k_factor * ((1 - result) - expected2)

        new_elo1 = int(round(new_elo1))
        new_elo2 = int(round(new_elo2))

        self.redis.hset(p1_key, "elo", new_elo1)
        self.redis.hset(p2_key, "elo", new_elo2)
        return new_elo1, new_elo2

    def get_match(self, match_id: str) -> Optional[dict]:
        match_key = f"match:{match_id}"
        if not self.redis.exists(match_key):
            return None
        data = self.redis.hgetall(match_key)
        return {
            "match_id": match_id,
            "players": json.loads(data["players"]),
            "region": data["region"],
            "status": data["status"]
        }