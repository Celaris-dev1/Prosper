from __future__ import annotations

import enum
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone


class FactionStatus(str, enum.Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DISBANDED = "disbanded"


class FactionMemberRole(str, enum.Enum):
    LEADER = "leader"
    OFFICER = "officer"
    MEMBER = "member"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


@dataclass
class Faction:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    description: str = ""
    status: FactionStatus = FactionStatus.ACTIVE
    created_at: datetime = field(default_factory=_utcnow)
    updated_at: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


@dataclass
class FactionMember:
    faction_id: str
    user_id: str
    role: FactionMemberRole = FactionMemberRole.MEMBER
    joined_at: datetime = field(default_factory=_utcnow)

    def to_dict(self) -> dict:
        return {
            "faction_id": self.faction_id,
            "user_id": self.user_id,
            "role": self.role.value,
            "joined_at": self.joined_at.isoformat(),
        }