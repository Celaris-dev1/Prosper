"""
Interfaces for external dependencies (AuthService, WorldService).
These are abstract base classes to be implemented by the actual services.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional

class UserInfo:
    """Represents a validated user."""
    def __init__(self, user_id: str, username: str, roles: List[str] = []):
        self.user_id = user_id
        self.username = username
        self.roles = roles

class AuthService(ABC):
    """Validates JWT tokens and returns user info."""
    @abstractmethod
    def validate_token(self, token: str) -> Optional[UserInfo]:
        """Return UserInfo if token valid, else None."""
        pass

class WorldService(ABC):
    """Provides world state information for chat routing."""
    @abstractmethod
    def get_player_zone(self, player_id: str) -> Optional[str]:
        """Return current zone ID for player, or None if offline."""
        pass

    @abstractmethod
    def get_party_members(self, player_id: str) -> List[str]:
        """Return list of player IDs in the same party as player_id."""
        pass

# Usage example (commented)
# auth = ConcreteAuthService()
# world = ConcreteWorldService()
# chat = ChatManager(auth, world)