from __future__ import annotations

import threading
from typing import Dict, List, Optional

from .models import Faction, FactionMember, FactionStatus, FactionMemberRole


class FactionRepository:
    """In-memory thread-safe repository for factions and members."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._factions: Dict[str, Faction] = {}
        self._members: Dict[str, Dict[str, FactionMember]] = {}  # faction_id -> {user_id: member}

    # ---- Faction CRUD ----

    def create_faction(self, faction: Faction) -> Faction:
        with self._lock:
            if faction.id in self._factions:
                raise ValueError(f"Faction with id {faction.id} already exists")
            self._factions[faction.id] = faction
            self._members[faction.id] = {}
            return faction

    def get_faction(self, faction_id: str) -> Optional[Faction]:
        with self._lock:
            return self._factions.get(faction_id)

    def list_factions(self, status: Optional[FactionStatus] = None) -> List[Faction]:
        with self._lock:
            factions = list(self._factions.values())
            if status is not None:
                factions = [f for f in factions if f.status == status]
            return factions

    def update_faction(self, faction: Faction) -> Faction:
        with self._lock:
            if faction.id not in self._factions:
                raise KeyError(f"Faction {faction.id} not found")
            self._factions[faction.id] = faction
            return faction

    def delete_faction(self, faction_id: str) -> None:
        with self._lock:
            if faction_id not in self._factions:
                raise KeyError(f"Faction {faction_id} not found")
            if self._members.get(faction_id):
                raise ValueError("Cannot delete faction with members")
            del self._factions[faction_id]
            del self._members[faction_id]

    # ---- Membership ----

    def add_member(self, member: FactionMember) -> FactionMember:
        with self._lock:
            if member.faction_id not in self._factions:
                raise KeyError(f"Faction {member.faction_id} not found")
            if member.user_id in self._members[member.faction_id]:
                raise ValueError(f"User {member.user_id} already in faction")
            self._members[member.faction_id][member.user_id] = member
            return member

    def remove_member(self, faction_id: str, user_id: str) -> None:
        with self._lock:
            if faction_id not in self._factions:
                raise KeyError(f"Faction {faction_id} not found")
            if user_id not in self._members[faction_id]:
                raise KeyError(f"User {user_id} not in faction")
            del self._members[faction_id][user_id]

    def get_member(self, faction_id: str, user_id: str) -> Optional[FactionMember]:
        with self._lock:
            return self._members.get(faction_id, {}).get(user_id)

    def list_members(self, faction_id: str) -> List[FactionMember]:
        with self._lock:
            if faction_id not in self._factions:
                raise KeyError(f"Faction {faction_id} not found")
            return list(self._members[faction_id].values())

    def update_member_role(self, faction_id: str, user_id: str, role: FactionMemberRole) -> FactionMember:
        with self._lock:
            member = self.get_member(faction_id, user_id)
            if member is None:
                raise KeyError(f"User {user_id} not in faction")
            member.role = role
            return member