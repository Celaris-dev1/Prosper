"""Manages chat channels, history, and broadcasting."""
import asyncio
from collections import deque
from typing import Dict, List, Optional, Set

from .config import Settings
from .profanity_filter import ProfanityFilter
from .rate_limiter import RateLimiter


class ChatManager:
    """Handles channel subscriptions and message routing."""

    def __init__(self, settings: Settings):
        """Initialize manager with settings."""
        self.settings = settings
        self.profanity = ProfanityFilter(settings.profanity_word_list)
        self.rate_limiter = RateLimiter(
            settings.rate_limit_messages_per_second,
            settings.rate_limit_burst,
        )

        # Channel name -> set of connected WebSocket objects
        self.channels: Dict[str, Set["WebSocket"]] = {
            "global": set(),
            "zone": set(),
            "party": set(),
        }
        # Channel name -> deque of (sender_id, timestamp, message)
        self.history: Dict[str, deque] = {
            "global": deque(maxlen=settings.global_history_size),
            "zone": deque(maxlen=settings.zone_history_size),
            "party": deque(maxlen=settings.party_history_size),
        }

        # Map player_id -> set of channels they are subscribed to
        self.player_channels: Dict[str, Set[str]] = defaultdict(set)

        # Lock for channel mutations (though asyncio is single-threaded, we keep for clarity)
        self._lock = asyncio.Lock()

    async def subscribe(self, player_id: str, channel: str, websocket) -> None:
        """Add a WebSocket to a channel and send history."""
        if channel not in self.channels:
            raise ValueError(f"Unknown channel: {channel}")
        async with self._lock:
            self.channels[channel].add(websocket)
            self.player_channels[player_id].add(channel)
        # Send recent history (last 50 messages)
        history = list(self.history[channel])[-50:]
        for sender, ts, msg in history:
            await websocket.send_json({
                "type": "history",
                "sender": sender,
                "timestamp": ts,
                "message": msg,
            })

    async def unsubscribe(self, player_id: str, channel: str, websocket) -> None:
        """Remove a WebSocket from a channel."""
        async with self._lock:
            self.channels[channel].discard(websocket)
            self.player_channels[player_id].discard(channel)
            if not self.player_channels[player_id]:
                del self.player_channels[player_id]

    async def send_message(self, player_id: str, channel: str, message: str) -> bool:
        """Validate, sanitize, rate-limit, store, and broadcast a message."""
        # Input validation
        if not message or len(message) > self.settings.max_message_length:
            return False
        channel = channel.lower()
        if channel not in self.channels:
            return False

        # Rate limit per player per channel
        rate_key = f"{player_id}:{channel}"
        if not self.rate_limiter.allow(rate_key):
            return False

        # Sanitize profanity
        clean_message = self.profanity.sanitize(message)

        # Store in history
        import time
        timestamp = time.time()
        self.history[channel].append((player_id, timestamp, clean_message))

        # Broadcast to all subscribers
        payload = {
            "type": "message",
            "channel": channel,
            "sender": player_id,
            "timestamp": timestamp,
            "message": clean_message,
        }
        async with self._lock:
            subscribers = list(self.channels[channel])
        for ws in subscribers:
            try:
                await ws.send_json(payload)
            except Exception:
                # Remove dead connections
                await self.unsubscribe(player_id, channel, ws)
        return True

    async def get_zone_channel_for_player(self, player_id: str) -> Optional[str]:
        """Get the zone channel name for a player (from world server)."""
        # In production, this would query world_server for the player's current zone.
        # For now, we return a placeholder zone ID.
        # This is a mock; actual integration would use world_server.get_player_zone(player_id)
        return f"zone_{player_id}"  # Example: each player in their own zone for demo

    async def get_party_channel_for_player(self, player_id: str) -> Optional[str]:
        """Get the party channel name for a player (from world server)."""
        # In production, this would query world_server for the player's party.
        # For now, return None (no party).
        return None