"""
Channel implementations for zone, party, and global chat.
Each channel manages subscribers and broadcasts messages.
"""
from abc import ABC, abstractmethod
from typing import Dict, Set, Callable, List, Any
from .interfaces import WorldService

class Channel(ABC):
    def __init__(self, channel_id: str, world_service: WorldService):
        self.channel_id = channel_id
        self.world_service = world_service
        self._subscribers: Set[str] = set()  # player IDs

    def subscribe(self, player_id: str) -> None:
        self._subscribers.add(player_id)

    def unsubscribe(self, player_id: str) -> None:
        self._subscribers.discard(player_id)

    @abstractmethod
    def can_send(self, player_id: str) -> bool:
        """Check if player is allowed to send to this channel."""
        pass

    @abstractmethod
    def get_recipients(self, sender_id: str) -> List[str]:
        """Return list of player IDs who should receive a message."""
        pass

    def broadcast(self, sender_id: str, message: str, sender_name: str) -> List[str]:
        """
        Send a message to all eligible recipients.
        Returns list of recipient IDs (for delivery via WebSocket).
        """
        if not self.can_send(sender_id):
            raise PermissionError("Player not allowed to send to this channel")
        recipients = self.get_recipients(sender_id)
        return recipients

class GlobalChannel(Channel):
    def can_send(self, player_id: str) -> bool:
        # Any authenticated player can send to global
        return True

    def get_recipients(self, sender_id: str) -> List[str]:
        # All subscribers (global channel subscribers are all online players)
        return list(self._subscribers)

class ZoneChannel(Channel):
    def can_send(self, player_id: str) -> bool:
        # Must be in the zone this channel represents
        zone = self.world_service.get_player_zone(player_id)
        return zone == self.channel_id

    def get_recipients(self, sender_id: str) -> List[str]:
        # Only subscribers in the same zone (we rely on world service to filter)
        # For simplicity, we return all subscribers; actual filtering done by world server.
        return list(self._subscribers)

class PartyChannel(Channel):
    def can_send(self, player_id: str) -> bool:
        # Must be a member of the party (channel_id is party ID)
        members = self.world_service.get_party_members(player_id)
        return player_id in members

    def get_recipients(self, sender_id: str) -> List[str]:
        # Return all party members (we can fetch via world service)
        return self.world_service.get_party_members(sender_id)

# Usage example:
# world = ConcreteWorldService()
# zone_ch = ZoneChannel("zone1", world)
# zone_ch.subscribe("player1")
# recipients = zone_ch.broadcast("player1", "hello", "Player1")