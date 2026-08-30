import redis
import json
import time
import uuid
import os
from typing import Optional, List, Dict, Tuple
from matchmaking_models import Player, Party, Region, Match

class MatchmakingQueue:
    def __init__(self, redis_url: str = None):
        self.redis = redis.Redis.from_url(
            redis_url or os.getenv("REDIS_URL", "redis://localhost:6379/0"),
            decode_responses=True
        )
        self.team_size = int(os.getenv("TEAM_SIZE", "5"))
        self.match_timeout = int(os.getenv("MATCH_TIMEOUT", "30"))  # seconds

    def _queue_key(self, region: Region) -> str:
        return f"queue:{region.value}"

    def _player_key(self, player_id: str) -> str:
        return f"player:{player_id}"

    def _party_key(self, party_id: str) -> str:
        return f"party:{party_id}"

    def _match_key(self, match_id: str) -> str:
        return f"match:{match_id}"

    def join_queue(self, player_id: str, region: Region, elo: int, party_id: Optional[str] = None) -> str:
        """
        Add player (or party) to the queue. Returns a queue_id.
        """
        queue_id = str(uuid.uuid4())
        # Store player info
        self.redis.hset(self._player_key(player_id), mapping={
            "elo": elo,
            "region": region.value,
            "party_id": party_id or "",
            "queue_id": queue_id,
            "joined_at": time.time()
        })
        if party_id:
            # Add party members to queue as a group
            # For simplicity, we assume party already exists in Redis (created by party service)
            party_data = self.redis.hgetall(self._party_key(party_id))
            if not party_data:
                raise ValueError("Party not found")
            member_ids = json.loads(party_data.get("member_ids", "[]"))
            # Add each member to the queue with the same queue_id
            for member_id in member_ids:
                self.redis.zadd(self._queue_key(region), {member_id: elo})
                self.redis.hset(self._player_key(member_id), "queue_id", queue_id)
        else:
            self.redis.zadd(self._queue_key(region), {player_id: elo})
        return queue_id

    def leave_queue(self, player_id: str) -> bool:
        """
        Remove player from queue. If party, remove all members.
        """
        player_data = self.redis.hgetall(self._player_key(player_id))
        if not player_data:
            return False
        region = Region(player_data["region"])
        party_id = player_data.get("party_id", "")
        if party_id:
            party_data = self.redis.hgetall(self._party_key(party_id))
            if party_data:
                member_ids = json.loads(party_data.get("member_ids", "[]"))
                for member_id in member_ids:
                    self.redis.zrem(self._queue_key(region), member_id)
                    self.redis.hdel(self._player_key(member_id), "queue_id")
        else:
            self.redis.zrem(self._queue_key(region), player_id)
            self.redis.hdel(self._player_key(player_id), "queue_id")
        return True

    def get_queue_status(self, player_id: str) -> dict:
        """
        Get queue status for a player.
        """
        player_data = self.redis.hgetall(self._player_key(player_id))
        if not player_data or "queue_id" not in player_data:
            return {"in_queue": False}
        region = Region(player_data["region"])
        queue_key = self._queue_key(region)
        # Get position in sorted set (0-based)
        rank = self.redis.zrank(queue_key, player_id)
        if rank is None:
            return {"in_queue": False}
        # Check if a match has been found for this player
        match_id = self.redis.get(f"match_pending:{player_id}")
        return {
            "in_queue": True,
            "position": rank + 1,
            "match_found": match_id is not None,
            "match_id": match_id
        }

    def find_matches(self) -> List[Match]:
        """
        Scan queues and form matches. Called periodically.
        """
        matches = []
        for region in Region:
            queue_key = self._queue_key(region)
            # Get all players in queue sorted by ELO
            players = self.redis.zrange(queue_key, 0, -1, withscores=True)
            if len(players) < self.team_size * 2:
                continue
            # Group into teams of team_size
            # Simple approach: take first team_size as team1, next team_size as team2
            # In a real system, you'd use more sophisticated matching.
            while len(players) >= self.team_size * 2:
                team1 = players[:self.team_size]
                team2 = players[self.team_size:self.team_size*2]
                # Remove these players from queue
                for player_id, _ in team1 + team2:
                    self.redis.zrem(queue_key, player_id)
                    self.redis.hdel(self._player_key(player_id), "queue_id")
                # Create match
                match_id = str(uuid.uuid4())
                match = Match(
                    match_id=match_id,
                    team1=[p[0] for p in team1],
                    team2=[p[0] for p in team2],
                    region=region,
                    created_at=time.time(),
                    expires_at=time.time() + self.match_timeout
                )
                # Store match
                self.redis.hset(self._match_key(match_id), mapping={
                    "team1": json.dumps(match.team1),
                    "team2": json.dumps(match.team2),
                    "region": region.value,
                    "status": "pending",
                    "created_at": match.created_at,
                    "expires_at": match.expires_at
                })
                # Set pending match for each player
                for player_id in match.team1 + match.team2:
                    self.redis.set(f"match_pending:{player_id}", match_id, ex=self.match_timeout)
                matches.append(match)
                players = players[self.team_size*2:]
        return matches

    def accept_match(self, match_id: str, player_id: str, accept: bool) -> bool:
        """
        Handle player acceptance/decline of a match.
        """
        match_data = self.redis.hgetall(self._match_key(match_id))
        if not match_data:
            return False
        if match_data["status"] != "pending":
            return False
        # Check if player is in match
        team1 = json.loads(match_data["team1"])
        team2 = json.loads(match_data["team2"])
        if player_id not in team1 + team2:
            return False
        # Store acceptance
        self.redis.hset(f"match_accept:{match_id}", player_id, "1" if accept else "0")
        # Check if all players have responded
        all_players = team1 + team2
        responses = self.redis.hgetall(f"match_accept:{match_id}")
        if len(responses) == len(all_players):
            # All responded
            if all(v == "1" for v in responses.values()):
                # All accepted
                self.redis.hset(self._match_key(match_id), "status", "accepted")
                # Clear pending matches
                for p in all_players:
                    self.redis.delete(f"match_pending:{p}")
                return True
            else:
                # Some declined, cancel match and requeue players
                self.redis.hset(self._match_key(match_id), "status", "declined")
                # Requeue players who accepted
                for p in all_players:
                    if responses.get(p) == "1":
                        # Re-add to queue
                        player_data = self.redis.hgetall(self._player_key(p))
                        if player_data:
                            region = Region(player_data["region"])
                            elo = int(player_data["elo"])
                            self.redis.zadd(self._queue_key(region), {p: elo})
                # Clean up
                self.redis.delete(f"match_accept:{match_id}")
                for p in all_players:
                    self.redis.delete(f"match_pending:{p}")
                return False
        return True

    def record_match_result(self, match_id: str, winner_team: int, scores: dict) -> dict:
        """
        Update ELO after match completion.
        """
        match_data = self.redis.hgetall(self._match_key(match_id))
        if not match_data:
            raise ValueError("Match not found")
        team1 = json.loads(match_data["team1"])
        team2 = json.loads(match_data["team2"])
        # Get current ELOs
        team1_elos = []
        team2_elos = []
        for p in team1:
            data = self.redis.hgetall(self._player_key(p))
            team1_elos.append((p, int(data.get("elo", 1000))))
        for p in team2:
            data = self.redis.hgetall(self._player_key(p))
            team2_elos.append((p, int(data.get("elo", 1000))))
        # Update ELO
        from matchmaking_elo import update_elo_team
        new_elos = update_elo_team(team1_elos, team2_elos, winner_team)
        # Persist new ELOs
        for player_id, new_elo in new_elos.items():
            self.redis.hset(self._player_key(player_id), "elo", new_elo)
        # Mark match completed
        self.redis.hset(self._match_key(match_id), "status", "completed")
        return new_elos