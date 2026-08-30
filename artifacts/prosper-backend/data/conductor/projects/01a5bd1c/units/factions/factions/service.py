from __future__ import annotations

from typing import List, Optional

from .models import Faction, FactionMember, FactionStatus, FactionMemberRole
from .repository import FactionRepository


class FactionService:
    """Business logic for faction management."""

    def __init__(self, repository: FactionRepository) -> None:
        self._repo = repository

    # ---- Faction operations ----

    def create_faction(self, name: str, description: str = "", leader_user_id: str = "") -> Faction:
        if not name or not name.strip():
            raise ValueError("Faction name cannot be empty")
        if len(name) > 100:
            raise ValueError("Faction name too long (max 100 chars)")
        faction = Faction(name=name.strip(), description=description.strip())
        self._repo.create_faction(faction)
        if leader_user_id:
            self.add_member(faction.id, leader_user_id, FactionMemberRole.LEADER)
        return faction

    def get_faction(self, faction_id: str) -> Optional[Faction]:
        return self._repo.get_faction(faction_id)

    def list_factions(self, status: Optional[FactionStatus] = None) -> List[Faction]:
        return self._repo.list_factions(status)

    def update_faction(self, faction_id: str, name: Optional[str] = None,
                       description: Optional[str] = None,
                       status: Optional[FactionStatus] = None) -> Faction:
        faction = self._repo.get_faction(faction_id)
        if faction is None:
            raise KeyError(f"Faction {faction_id} not found")
        if name is not None:
            if not name.strip():
                raise ValueError("Faction name cannot be empty")
            faction.name = name.strip()
        if description is not None:
            faction.description = description.strip()
        if status is not None:
            if status == FactionStatus.DISBANDED and self.list_members(faction_id):
                raise ValueError("Cannot disband a faction with members")
            faction.status = status
        faction.updated_at = faction.updated_at  # would set now, but dataclass doesn't auto-update
        # We'll manually set updated_at to now
        from datetime import datetime, timezone
        faction.updated_at = datetime.now(timezone.utc)
        return self._repo.update_faction(faction)

    def delete_faction(self, faction_id: str) -> None:
        self._repo.delete_faction(faction_id)

    # ---- Membership operations ----

    def add_member(self, faction_id: str, user_id: str, role: FactionMemberRole = FactionMemberRole.MEMBER) -> FactionMember:
        faction = self._repo.get_faction(faction_id)
        if faction is None:
            raise KeyError(f"Faction {faction_id} not found")
        if faction.status != FactionStatus.ACTIVE:
            raise ValueError("Cannot join a non-active faction")
        member = FactionMember(faction_id=faction_id, user_id=user_id, role=role)
        return self._repo.add_member(member)

    def remove_member(self, faction_id: str, user_id: str) -> None:
        member = self._repo.get_member(faction_id, user_id)
        if member is None:
            raise KeyError(f"User {user_id} not in faction")
        if member.role == FactionMemberRole.LEADER:
            raise ValueError("Leader cannot leave faction; transfer leadership first")
        self._repo.remove_member(faction_id, user_id)

    def list_members(self, faction_id: str) -> List[FactionMember]:
        return self._repo.list_members(faction_id)

    def get_member(self, faction_id: str, user_id: str) -> Optional[FactionMember]:
        return self._repo.get_member(faction_id, user_id)

    def update_member_role(self, faction_id: str, user_id: str, role: FactionMemberRole) -> FactionMember:
        member = self._repo.get_member(faction_id, user_id)
        if member is None:
            raise KeyError(f"User {user_id} not in faction")
        if role == FactionMemberRole.LEADER:
            # Only current leader can transfer leadership
            # For simplicity, we allow any caller with permission; actual auth handled at API layer
            pass
        return self._repo.update_member_role(faction_id, user_id, role)