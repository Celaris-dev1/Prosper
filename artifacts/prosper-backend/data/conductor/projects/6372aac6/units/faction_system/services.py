from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from models import (
    Diplomacy,
    DiplomacyStatus,
    Faction,
    FactionMember,
    FactionType,
    Reputation,
    Territory,
)
from schemas import (
    DiplomacyUpdate,
    FactionCreate,
    FactionUpdate,
    ReputationUpdate,
    TerritoryClaim,
)


def _get_faction_or_404(db: Session, faction_id: int) -> Faction:
    faction = db.get(Faction, faction_id)
    if not faction:
        raise HTTPException(status_code=404, detail="Faction not found")
    return faction


def _get_member_or_403(db: Session, faction_id: int, user_id: int) -> FactionMember:
    member = db.scalar(
        select(FactionMember).where(
            FactionMember.faction_id == faction_id,
            FactionMember.user_id == user_id,
        )
    )
    if not member:
        raise HTTPException(status_code=403, detail="Not a member of this faction")
    return member


def _require_role(member: FactionMember, allowed_roles: set[str]) -> None:
    if member.role not in allowed_roles:
        raise HTTPException(status_code=403, detail="Insufficient permissions")


def create_faction(db: Session, user_id: int, data: FactionCreate) -> Faction:
    # Check parent exists if provided
    if data.parent_id is not None:
        _get_faction_or_404(db, data.parent_id)

    faction = Faction(
        name=data.name,
        description=data.description,
        faction_type=data.faction_type,
        parent_id=data.parent_id,
    )
    db.add(faction)
    db.flush()  # to get faction.id

    # Creator becomes leader
    member = FactionMember(faction_id=faction.id, user_id=user_id, role="leader")
    db.add(member)
    db.commit()
    db.refresh(faction)
    return faction


def update_faction(db: Session, faction_id: int, user_id: int, data: FactionUpdate) -> Faction:
    faction = _get_faction_or_404(db, faction_id)
    member = _get_member_or_403(db, faction_id, user_id)
    _require_role(member, {"leader", "officer"})

    if data.name is not None:
        faction.name = data.name
    if data.description is not None:
        faction.description = data.description
    if data.faction_type is not None:
        faction.faction_type = data.faction_type
    if data.parent_id is not None:
        # Prevent circular hierarchy
        if data.parent_id == faction.id:
            raise HTTPException(status_code=400, detail="Cannot set parent to itself")
        parent = _get_faction_or_404(db, data.parent_id)
        # Check if parent is a descendant of this faction
        current = parent
        while current is not None:
            if current.id == faction.id:
                raise HTTPException(status_code=400, detail="Circular hierarchy not allowed")
            current = current.parent
        faction.parent_id = data.parent_id

    db.commit()
    db.refresh(faction)
    return faction


def delete_faction(db: Session, faction_id: int, user_id: int) -> None:
    faction = _get_faction_or_404(db, faction_id)
    member = _get_member_or_403(db, faction_id, user_id)
    _require_role(member, {"leader"})

    # Only allow deletion if no children and no members other than the leader
    if faction.children:
        raise HTTPException(status_code=400, detail="Cannot delete faction with child factions")
    other_members = db.scalar(
        select(FactionMember).where(
            FactionMember.faction_id == faction_id,
            FactionMember.user_id != user_id,
        )
    )
    if other_members:
        raise HTTPException(status_code=400, detail="Cannot delete faction with other members")

    db.delete(faction)
    db.commit()


def join_faction(db: Session, faction_id: int, user_id: int) -> FactionMember:
    faction = _get_faction_or_404(db, faction_id)
    # Check if already a member
    existing = db.scalar(
        select(FactionMember).where(
            FactionMember.faction_id == faction_id,
            FactionMember.user_id == user_id,
        )
    )
    if existing:
        raise HTTPException(status_code=400, detail="Already a member")

    member = FactionMember(faction_id=faction_id, user_id=user_id, role="member")
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


def leave_faction(db: Session, faction_id: int, user_id: int) -> None:
    member = _get_member_or_403(db, faction_id, user_id)
    if member.role == "leader":
        # Leader cannot leave; must transfer or delete
        raise HTTPException(status_code=400, detail="Leader cannot leave; transfer leadership or delete faction")
    db.delete(member)
    db.commit()


def promote_member(db: Session, faction_id: int, user_id: int, target_user_id: int, new_role: str) -> FactionMember:
    faction = _get_faction_or_404(db, faction_id)
    actor = _get_member_or_403(db, faction_id, user_id)
    _require_role(actor, {"leader"})

    if new_role not in {"leader", "officer", "member"}:
        raise HTTPException(status_code=400, detail="Invalid role")

    target = db.scalar(
        select(FactionMember).where(
            FactionMember.faction_id == faction_id,
            FactionMember.user_id == target_user_id,
        )
    )
    if not target:
        raise HTTPException(status_code=404, detail="Target user not in faction")

    if new_role == "leader":
        # Demote current leader to officer
        actor.role = "officer"
        target.role = "leader"
    else:
        target.role = new_role

    db.commit()
    db.refresh(target)
    return target


def set_reputation(db: Session, faction_id: int, other_faction_id: int, user_id: int, data: ReputationUpdate) -> Reputation:
    faction = _get_faction_or_404(db, faction_id)
    other = _get_faction_or_404(db, other_faction_id)
    if faction_id == other_faction_id:
        raise HTTPException(status_code=400, detail="Cannot set reputation with self")

    member = _get_member_or_403(db, faction_id, user_id)
    _require_role(member, {"leader", "officer"})

    rep = db.scalar(
        select(Reputation).where(
            Reputation.faction_id == faction_id,
            Reputation.other_faction_id == other_faction_id,
        )
    )
    if rep is None:
        rep = Reputation(faction_id=faction_id, other_faction_id=other_faction_id, value=data.value)
        db.add(rep)
    else:
        rep.value = data.value

    db.commit()
    db.refresh(rep)
    return rep


def set_diplomacy(db: Session, faction_id: int, other_faction_id: int, user_id: int, data: DiplomacyUpdate) -> Diplomacy:
    faction = _get_faction_or_404(db, faction_id)
    other = _get_faction_or_404(db, other_faction_id)
    if faction_id == other_faction_id:
        raise HTTPException(status_code=400, detail="Cannot set diplomacy with self")

    member = _get_member_or_403(db, faction_id, user_id)
    _require_role(member, {"leader"})

    dipl = db.scalar(
        select(Diplomacy).where(
            Diplomacy.faction_id == faction_id,
            Diplomacy.other_faction_id == other_faction_id,
        )
    )
    if dipl is None:
        dipl = Diplomacy(faction_id=faction_id, other_faction_id=other_faction_id, status=data.status)
        db.add(dipl)
    else:
        dipl.status = data.status

    db.commit()
    db.refresh(dipl)
    return dipl


def claim_territory(db: Session, faction_id: int, user_id: int, data: TerritoryClaim) -> Territory:
    faction = _get_faction_or_404(db, faction_id)
    member = _get_member_or_403(db, faction_id, user_id)
    _require_role(member, {"leader", "officer"})

    # Check if territory already claimed
    existing = db.scalar(
        select(Territory).where(
            Territory.system_id == data.system_id,
            Territory.planet_id == data.planet_id,
        )
    )
    if existing:
        raise HTTPException(status_code=409, detail="Territory already claimed")

    territory = Territory(
        faction_id=faction_id,
        system_id=data.system_id,
        planet_id=data.planet_id,
    )
    db.add(territory)
    db.commit()
    db.refresh(territory)
    return territory


def release_territory(db: Session, faction_id: int, territory_id: int, user_id: int) -> None:
    territory = db.get(Territory, territory_id)
    if not territory:
        raise HTTPException(status_code=404, detail="Territory not found")
    if territory.faction_id != faction_id:
        raise HTTPException(status_code=403, detail="Territory not owned by this faction")

    member = _get_member_or_403(db, faction_id, user_id)
    _require_role(member, {"leader", "officer"})

    db.delete(territory)
    db.commit()