from sqlalchemy.orm import Session
from sqlalchemy import select, func
from . import models, schemas
from fastapi import HTTPException
import uuid

class FactionService:
    @staticmethod
    def create_faction(db: Session, data: schemas.FactionCreate, leader_id: str) -> models.Faction:
        # Check if parent exists if provided
        if data.parent_id:
            parent = db.get(models.Faction, data.parent_id)
            if not parent:
                raise HTTPException(status_code=404, detail="Parent faction not found")
            # Validate hierarchy: nation > guild > squad
            if data.type == models.FactionType.NATION:
                raise HTTPException(status_code=400, detail="Nation cannot have a parent")
            if data.type == models.FactionType.GUILD and parent.type != models.FactionType.NATION:
                raise HTTPException(status_code=400, detail="Guild must belong to a Nation")
            if data.type == models.FactionType.SQUAD and parent.type != models.FactionType.GUILD:
                raise HTTPException(status_code=400, detail="Squad must belong to a Guild")

        faction = models.Faction(
            name=data.name,
            type=data.type,
            parent_id=data.parent_id,
            leader_id=leader_id,
            description=data.description
        )
        db.add(faction)
        db.flush()  # to get faction.id
        # Add leader as member with role LEADER
        member = models.FactionMember(
            faction_id=faction.id,
            player_id=leader_id,
            role=models.MemberRole.LEADER
        )
        db.add(member)
        db.commit()
        db.refresh(faction)
        return faction

    @staticmethod
    def get_faction(db: Session, faction_id: uuid.UUID) -> models.Faction:
        faction = db.get(models.Faction, faction_id)
        if not faction:
            raise HTTPException(status_code=404, detail="Faction not found")
        return faction

    @staticmethod
    def list_factions(db: Session, skip: int = 0, limit: int = 100) -> list[models.Faction]:
        return db.scalars(select(models.Faction).offset(skip).limit(limit)).all()

    @staticmethod
    def update_faction(db: Session, faction_id: uuid.UUID, data: schemas.FactionUpdate, player_id: str) -> models.Faction:
        faction = FactionService.get_faction(db, faction_id)
        # Only leader or officer can update
        member = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_id,
                models.FactionMember.player_id == player_id
            )
        )
        if not member or member.role not in [models.MemberRole.LEADER, models.MemberRole.OFFICER]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        if data.name is not None:
            faction.name = data.name
        if data.description is not None:
            faction.description = data.description
        db.commit()
        db.refresh(faction)
        return faction

    @staticmethod
    def delete_faction(db: Session, faction_id: uuid.UUID, player_id: str):
        faction = FactionService.get_faction(db, faction_id)
        if faction.leader_id != player_id:
            raise HTTPException(status_code=403, detail="Only leader can delete faction")
        db.delete(faction)
        db.commit()

    @staticmethod
    def join_faction(db: Session, faction_id: uuid.UUID, player_id: str) -> models.FactionMember:
        faction = FactionService.get_faction(db, faction_id)
        # Check if already a member
        existing = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_id,
                models.FactionMember.player_id == player_id
            )
        )
        if existing:
            raise HTTPException(status_code=400, detail="Already a member")
        member = models.FactionMember(
            faction_id=faction_id,
            player_id=player_id,
            role=models.MemberRole.MEMBER
        )
        db.add(member)
        db.commit()
        db.refresh(member)
        return member

    @staticmethod
    def leave_faction(db: Session, faction_id: uuid.UUID, player_id: str):
        member = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_id,
                models.FactionMember.player_id == player_id
            )
        )
        if not member:
            raise HTTPException(status_code=404, detail="Membership not found")
        if member.role == models.MemberRole.LEADER:
            raise HTTPException(status_code=400, detail="Leader cannot leave; transfer leadership first")
        db.delete(member)
        db.commit()

    @staticmethod
    def change_member_role(db: Session, faction_id: uuid.UUID, target_player_id: str, new_role: models.MemberRole, actor_id: str):
        faction = FactionService.get_faction(db, faction_id)
        actor = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_id,
                models.FactionMember.player_id == actor_id
            )
        )
        if not actor or actor.role not in [models.MemberRole.LEADER, models.MemberRole.OFFICER]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        target = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_id,
                models.FactionMember.player_id == target_player_id
            )
        )
        if not target:
            raise HTTPException(status_code=404, detail="Target member not found")
        # Only leader can promote to leader
        if new_role == models.MemberRole.LEADER and actor.role != models.MemberRole.LEADER:
            raise HTTPException(status_code=403, detail="Only leader can assign leader role")
        target.role = new_role
        db.commit()
        db.refresh(target)
        return target

    @staticmethod
    def update_reputation(db: Session, faction_id: uuid.UUID, player_id: str, value: int) -> models.Reputation:
        faction = FactionService.get_faction(db, faction_id)
        rep = db.scalar(
            select(models.Reputation).where(
                models.Reputation.faction_id == faction_id,
                models.Reputation.player_id == player_id
            )
        )
        if rep:
            rep.value = value
        else:
            rep = models.Reputation(faction_id=faction_id, player_id=player_id, value=value)
            db.add(rep)
        db.commit()
        db.refresh(rep)
        return rep

    @staticmethod
    def get_reputation(db: Session, faction_id: uuid.UUID, player_id: str) -> models.Reputation:
        rep = db.scalar(
            select(models.Reputation).where(
                models.Reputation.faction_id == faction_id,
                models.Reputation.player_id == player_id
            )
        )
        if not rep:
            raise HTTPException(status_code=404, detail="Reputation not found")
        return rep

    @staticmethod
    def set_diplomacy(db: Session, faction_a_id: uuid.UUID, faction_b_id: uuid.UUID, status: models.DiplomacyStatus, actor_id: str) -> models.Diplomacy:
        if faction_a_id == faction_b_id:
            raise HTTPException(status_code=400, detail="Cannot set diplomacy with self")
        faction_a = FactionService.get_faction(db, faction_a_id)
        faction_b = FactionService.get_faction(db, faction_b_id)
        # Check actor is leader or officer of faction_a
        actor = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_a_id,
                models.FactionMember.player_id == actor_id
            )
        )
        if not actor or actor.role not in [models.MemberRole.LEADER, models.MemberRole.OFFICER]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        # Check existing diplomacy
        diplomacy = db.scalar(
            select(models.Diplomacy).where(
                ((models.Diplomacy.faction_a_id == faction_a_id) & (models.Diplomacy.faction_b_id == faction_b_id)) |
                ((models.Diplomacy.faction_a_id == faction_b_id) & (models.Diplomacy.faction_b_id == faction_a_id))
            )
        )
        if diplomacy:
            diplomacy.status = status
        else:
            diplomacy = models.Diplomacy(
                faction_a_id=faction_a_id,
                faction_b_id=faction_b_id,
                status=status
            )
            db.add(diplomacy)
        db.commit()
        db.refresh(diplomacy)
        return diplomacy

    @staticmethod
    def get_diplomacy(db: Session, faction_a_id: uuid.UUID, faction_b_id: uuid.UUID) -> models.Diplomacy:
        diplomacy = db.scalar(
            select(models.Diplomacy).where(
                ((models.Diplomacy.faction_a_id == faction_a_id) & (models.Diplomacy.faction_b_id == faction_b_id)) |
                ((models.Diplomacy.faction_a_id == faction_b_id) & (models.Diplomacy.faction_b_id == faction_a_id))
            )
        )
        if not diplomacy:
            raise HTTPException(status_code=404, detail="Diplomacy not found")
        return diplomacy

    @staticmethod
    def claim_territory(db: Session, faction_id: uuid.UUID, data: schemas.TerritoryCreate, actor_id: str) -> models.Territory:
        faction = FactionService.get_faction(db, faction_id)
        actor = db.scalar(
            select(models.FactionMember).where(
                models.FactionMember.faction_id == faction_id,
                models.FactionMember.player_id == actor_id
            )
        )
        if not actor or actor.role not in [models.MemberRole.LEADER, models.MemberRole.OFFICER]:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        # Check if territory name already exists
        existing = db.scalar(select(models.Territory).where(models.Territory.name == data.name))
        if existing:
            raise HTTPException(status_code=400, detail="Territory name already taken")
        territory = models.Territory(
            name=data.name,
            faction_id=faction_id,
            location=data.location
        )
        db.add(territory)
        db.commit()
        db.refresh(territory)
        return territory

    @staticmethod
    def list_territories(db: Session, faction_id: uuid.UUID) -> list[models.Territory]:
        return db.scalars(select(models.Territory).where(models.Territory.faction_id == faction_id)).all()