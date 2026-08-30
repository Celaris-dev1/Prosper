from __future__ import annotations

import json
import logging
from typing import List, Optional

import redis.asyncio as aioredis

from .models import Player

logger = logging.getLogger(__name__)


class RedisClient:
    """Async Redis wrapper for matchmaking queue operations."""

    def __init__(self, redis_url: str):
        self.redis = aioredis.from_url(redis_url, decode_responses=True)

    async def add_to_queue(self, player: Player, mode: str, queue_type: str) -> None:
        """Add player to the sorted set for the given mode/queue_type."""
        key = self._queue_key(player.region, mode, queue_type)
        # Store player data in a hash for quick retrieval
        player_key = self._player_key(player.id)
        await self.redis.hset(player_key, mapping={
            "id": player.id,
            "elo": player.elo,
            "region": player.region,
            "party_id": player.party_id or "",
            "mode": mode,
            "queue_type": queue_type,
        })
        # Add to sorted set with score = elo
        await self.redis.zadd(key, {player.id: player.elo})
        logger.debug("Player %s added to queue %s", player.id, key)

    async def remove_from_queue(self, player_id: str, region: str, mode: str, queue_type: str) -> None:
        """Remove player from the queue."""
        key = self._queue_key(region, mode, queue_type)
        await self.redis.zrem(key, player_id)
        await self.redis.delete(self._player_key(player_id))
        logger.debug("Player %s removed from queue", player_id)

    async def get_queue(self, region: str, mode: str, queue_type: str, min_elo: int, max_elo: int) -> List[Player]:
        """Fetch players in the given ELO range from the queue."""
        key = self._queue_key(region, mode, queue_type)
        player_ids = await self.redis.zrangebyscore(key, min_elo, max_elo)
        players = []
        for pid in player_ids:
            data = await self.redis.hgetall(self._player_key(pid))
            if data:
                players.append(Player(
                    id=data["id"],
                    elo=int(data["elo"]),
                    region=data["region"],
                    party_id=data.get("party_id") or None,
                ))
        return players

    async def get_player(self, player_id: str) -> Optional[Player]:
        data = await self.redis.hgetall(self._player_key(player_id))
        if not data:
            return None
        return Player(
            id=data["id"],
            elo=int(data["elo"]),
            region=data["region"],
            party_id=data.get("party_id") or None,
        )

    async def remove_players_from_queue(self, players: List[Player], mode: str, queue_type: str) -> None:
        """Remove multiple players from the queue (used after match found)."""
        for player in players:
            await self.remove_from_queue(player.id, player.region, mode, queue_type)

    async def close(self) -> None:
        await self.redis.close()

    @staticmethod
    def _queue_key(region: str, mode: str, queue_type: str) -> str:
        return f"queue:{region}:{mode}:{queue_type}"

    @staticmethod
    def _player_key(player_id: str) -> str:
        return f"player:{player_id}"