from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Dict, List, Optional, Tuple

from .models import MatchFound, MatchMode, Player, QueueType
from .redis_client import RedisClient

logger = logging.getLogger(__name__)


class WorldServerClient:
    """Minimal client to create matches on the world server."""

    def __init__(self, base_url: str):
        self.base_url = base_url

    async def create_match(self, players: List[str], mode: str) -> dict:
        # In production, this would call the world_server API.
        # For now, we simulate a response.
        await asyncio.sleep(0.1)
        return {
            "match_id": str(uuid.uuid4()),
            "server_info": {
                "host": "127.0.0.1",
                "port": 7777,
                "region": "auto",
            },
        }


class MatchmakingService:
    """Core matchmaking logic: ELO-based, region-aware, party support."""

    def __init__(self, redis: RedisClient, world_server: WorldServerClient):
        self.redis = redis
        self.world_server = world_server
        self._matching_lock = asyncio.Lock()
        self._running = False
        self._task: Optional[asyncio.Task] = None

    async def enqueue(self, player: Player, mode: MatchMode, queue_type: QueueType) -> str:
        """Add player/party to the queue and return a ticket ID."""
        ticket_id = str(uuid.uuid4())
        # Store ticket mapping (could be in Redis, but for simplicity we just return)
        await self.redis.add_to_queue(player, mode.value, queue_type.value)
        return ticket_id

    async def cancel(self, player_id: str, region: str, mode: MatchMode, queue_type: QueueType) -> bool:
        """Remove player from the queue."""
        await self.redis.remove_from_queue(player_id, region, mode.value, queue_type.value)
        return True

    async def start(self) -> None:
        """Start the background matching loop."""
        if self._running:
            return
        self._running = True
        self._task = asyncio.create_task(self._matching_loop())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _matching_loop(self) -> None:
        """Periodically attempt to form matches."""
        while self._running:
            try:
                await self._try_match_all_queues()
            except Exception as e:
                logger.exception("Error in matching loop: %s", e)
            await asyncio.sleep(5)  # check every 5 seconds

    async def _try_match_all_queues(self) -> None:
        """Iterate over all active regions/modes/queue types and attempt matches."""
        # In a real system, we'd maintain a list of active queues.
        # For simplicity, we'll scan a fixed set of combinations.
        regions = ["us-east", "eu-west", "ap-southeast"]  # could be dynamic
        modes = [mode for mode in MatchMode]
        queue_types = [qt for qt in QueueType]

        for region in regions:
            for mode in modes:
                for qt in queue_types:
                    await self._try_match(region, mode, qt)

    async def _try_match(self, region: str, mode: MatchMode, queue_type: QueueType) -> None:
        """Attempt to form a match for a specific queue."""
        async with self._matching_lock:
            # Determine required players per match
            required = self._required_players(mode)
            # Fetch all players in queue (we'll use a broad ELO range for simplicity)
            # In production, we'd use a sliding window around a target ELO.
            players = await self.redis.get_queue(region, mode.value, queue_type.value, 0, 5000)
            if len(players) < required:
                return

            # Group by party_id (None means solo)
            parties: Dict[Optional[str], List[Player]] = {}
            for p in players:
                parties.setdefault(p.party_id, []).append(p)

            # Sort parties by average ELO
            party_list = sorted(
                parties.items(),
                key=lambda kv: sum(p.elo for p in kv[1]) / len(kv[1]),
            )

            # Greedy: take parties until we have enough players
            selected_players: List[Player] = []
            selected_party_ids: List[Optional[str]] = []
            for party_id, party_players in party_list:
                if len(selected_players) + len(party_players) <= required:
                    selected_players.extend(party_players)
                    selected_party_ids.append(party_id)
                    if len(selected_players) == required:
                        break

            if len(selected_players) != required:
                return  # not enough players

            # Create match via world server
            player_ids = [p.id for p in selected_players]
            match_info = await self.world_server.create_match(player_ids, mode.value)
            match = MatchFound(
                match_id=match_info["match_id"],
                players=player_ids,
                server_info=match_info["server_info"],
            )
            logger.info("Match created: %s", match)

            # Remove matched players from queue
            await self.redis.remove_players_from_queue(selected_players, mode.value, queue_type.value)

            # In production, we'd notify players via WebSocket or push.

    @staticmethod
    def _required_players(mode: MatchMode) -> int:
        if mode == MatchMode.ONE_V_ONE:
            return 2
        elif mode == MatchMode.FIVE_V_FIVE:
            return 10
        elif mode == MatchMode.TEN_V_TEN:
            return 20
        return 2