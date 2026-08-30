"""Redis-backed matchmaking queue and matchmaker."""
import os
import time
import uuid
import logging
from typing import List, Optional, Tuple, Dict, Any

import redis
from pydantic import ValidationError

from .models import MatchRequest, Match, Region, GameMode
from .elo import expected_score, update_rating

logger = logging.getLogger(__name__)


class MatchmakingQueue:
    """
    Manages the matchmaking queue using Redis sorted sets.
    Each queue is keyed by region and game mode, with score = ELO.
    """

    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self.request_key_prefix = "matchmaking:request:"
        self.queue_key_prefix = "matchmaking:queue:"

    def _queue_key(self, region: Region, mode: GameMode) -> str:
        return f"{self.queue_key_prefix}{region.value}:{mode.value}"

    def _request_key(self, request_id: str) -> str:
        return f"{self.request_key_prefix}{request_id}"

    def enqueue(self, request: MatchRequest, elo: int) -> None:
        """
        Add a request to the queue.
        Stores request metadata in a hash and adds the request ID to the sorted set.
        """
        key = self._queue_key(request.region, request.mode)
        # Store request data
        request_data = request.model_dump_json()
        self.redis.hset(self._request_key(request.request_id), mapping={
            "data": request_data,
            "elo": elo,
            "enqueued_at": time.time()
        })
        # Add to sorted set with score = elo
        self.redis.zadd(key, {request.request_id: elo})
        logger.info("Enqueued request %s with ELO %d", request.request_id, elo)

    def dequeue(self, request_id: str) -> Optional[MatchRequest]:
        """
        Remove a request from the queue and return it.
        Returns None if not found.
        """
        # Find which queue it's in (we need to search all queues, but we can store a mapping)
        # For simplicity, we'll assume we know the region/mode from the request data.
        # We'll fetch the request data first.
        request_data = self.redis.hgetall(self._request_key(request_id))
        if not request_data:
            return None
        # Parse request
        try:
            request = MatchRequest.model_validate_json(request_data[b"data"])
        except ValidationError:
            logger.error("Invalid request data for %s", request_id)
            return None
        # Remove from sorted set
        key = self._queue_key(request.region, request.mode)
        self.redis.zrem(key, request_id)
        # Delete request data
        self.redis.delete(self._request_key(request_id))
        return request

    def find_candidates(self, region: Region, mode: GameMode, elo: int, max_diff: int = 100) -> List[str]:
        """
        Find request IDs in the queue within a given ELO range.
        Returns a list of request IDs sorted by ELO proximity.
        """
        key = self._queue_key(region, mode)
        min_elo = elo - max_diff
        max_elo = elo + max_diff
        # Get all IDs in range
        ids = self.redis.zrangebyscore(key, min_elo, max_elo)
        return [id.decode() for id in ids]

    def get_elo(self, request_id: str) -> Optional[int]:
        """Get the ELO for a queued request."""
        data = self.redis.hget(self._request_key(request_id), "elo")
        if data is None:
            return None
        return int(data)

    def remove_all(self, request_id: str) -> None:
        """Remove a request from all queues (used for cleanup)."""
        # We'll just call dequeue, but we need to know the queue.
        # For simplicity, we'll search all possible keys.
        for region in Region:
            for mode in GameMode:
                key = self._queue_key(region, mode)
                if self.redis.zrem(key, request_id):
                    self.redis.delete(self._request_key(request_id))
                    return


class Matchmaker:
    """
    Orchestrates matchmaking: enqueue requests, find compatible opponents, form matches.
    """

    def __init__(self, queue: MatchmakingQueue, max_elo_diff: int = 100):
        self.queue = queue
        self.max_elo_diff = max_elo_diff

    def enqueue_player(self, player_id: str, region: Region, mode: GameMode, elo: int) -> str:
        """Enqueue a solo player."""
        request = MatchRequest(
            request_id=str(uuid.uuid4()),
            player_id=player_id,
            mode=mode,
            region=region
        )
        self.queue.enqueue(request, elo)
        return request.request_id

    def enqueue_party(self, party_id: str, region: Region, mode: GameMode, avg_elo: int) -> str:
        """Enqueue a party (treated as a single entity)."""
        request = MatchRequest(
            request_id=str(uuid.uuid4()),
            party_id=party_id,
            mode=mode,
            region=region
        )
        self.queue.enqueue(request, avg_elo)
        return request.request_id

    def try_match(self, region: Region, mode: GameMode) -> Optional[Match]:
        """
        Attempt to form a match by finding two compatible requests.
        Returns a Match if successful, else None.
        """
        # Get all request IDs in the queue for this region/mode
        # We'll use a simple approach: pick the first request, find a candidate.
        # For production, we'd use a more sophisticated algorithm.
        key = f"matchmaking:queue:{region.value}:{mode.value}"
        # Get all IDs with scores
        all_entries = self.queue.redis.zrange(key, 0, -1, withscores=True)
        if len(all_entries) < 2:
            return None

        # Convert to list of (id, elo)
        entries = [(id.decode(), int(score)) for id, score in all_entries]

        # Sort by ELO
        entries.sort(key=lambda x: x[1])

        # Try to find a pair with ELO diff <= max_elo_diff
        for i in range(len(entries) - 1):
            id1, elo1 = entries[i]
            id2, elo2 = entries[i + 1]
            if abs(elo1 - elo2) <= self.max_elo_diff:
                # Found a pair
                request1 = self.queue.dequeue(id1)
                request2 = self.queue.dequeue(id2)
                if request1 is None or request2 is None:
                    # One was already removed, skip
                    continue
                # Form match
                match = self._create_match(request1, request2, region, mode)
                return match
        return None

    def _create_match(self, req1: MatchRequest, req2: MatchRequest, region: Region, mode: GameMode) -> Match:
        """Create a match from two requests."""
        # Determine team members
        team1 = self._get_team_members(req1)
        team2 = self._get_team_members(req2)
        match = Match(
            match_id=str(uuid.uuid4()),
            team1=team1,
            team2=team2,
            region=region,
            mode=mode,
            created_at=time.time()
        )
        logger.info("Created match %s", match.match_id)
        return match

    def _get_team_members(self, req: MatchRequest) -> List[str]:
        """Extract player IDs from a request."""
        if req.player_id:
            return [req.player_id]
        elif req.party_id:
            # In a real system, we'd fetch party members from the world server.
            # For now, we'll return a placeholder (party ID) to indicate the party.
            # This should be replaced with actual member IDs.
            return [f"party:{req.party_id}"]
        else:
            raise ValueError("Request has no player or party ID")