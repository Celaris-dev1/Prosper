from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from . import schemas, services, models
from .dependencies import get_current_player
from .database import get_db
from typing import List
import uuid

router = APIRouter(prefix="/factions", tags=["factions"])

@router.post("", response_model=schemas.FactionResponse, status_code=201)
def create_faction(
    data: schemas.FactionCreate,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    faction = services.FactionService.create_faction(db, data, player_id)
    return faction

@router.get("", response_model=List[schemas.FactionResponse])
def list_factions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    db: Session = Depends(get_db)
):
    factions = services.FactionService.list_factions(db, skip, limit)
    # Add member_count and territory_count
    result = []
    for f in factions:
        result.append({
            **f.__dict__,
            "member_count": len(f.members),
            "territory_count": len(f.territories)
        })
    return result

@router.get("/{faction_id}", response_model=schemas.FactionResponse)
def get_faction(faction_id: uuid.UUID, db: Session = Depends(get_db)):
    faction = services.FactionService.get_faction(db, faction_id)
    return {
        **faction.__dict__,
        "member_count": len(faction.members),
        "territory_count": len(faction.territories)
    }

@router.patch("/{faction_id}", response_model=schemas.FactionResponse)
def update_faction(
    faction_id: uuid.UUID,
    data: schemas.FactionUpdate,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    faction = services.FactionService.update_faction(db, faction_id, data, player_id)
    return {
        **faction.__dict__,
        "member_count": len(faction.members),
        "territory_count": len(faction.territories)
    }

@router.delete("/{faction_id}", response_model=schemas.MessageResponse)
def delete_faction(
    faction_id: uuid.UUID,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    services.FactionService.delete_faction(db, faction_id, player_id)
    return {"message": "Faction deleted"}

@router.post("/{faction_id}/join", response_model=schemas.FactionMemberResponse, status_code=201)
def join_faction(
    faction_id: uuid.UUID,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    member = services.FactionService.join_faction(db, faction_id, player_id)
    return member

@router.post("/{faction_id}/leave", response_model=schemas.MessageResponse)
def leave_faction(
    faction_id: uuid.UUID,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    services.FactionService.leave_faction(db, faction_id, player_id)
    return {"message": "Left faction"}

@router.patch("/{faction_id}/members/{target_player_id}/role", response_model=schemas.FactionMemberResponse)
def change_member_role(
    faction_id: uuid.UUID,
    target_player_id: str,
    new_role: schemas.MemberRole,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    member = services.FactionService.change_member_role(
        db, faction_id, target_player_id, new_role, player_id
    )
    return member

@router.put("/{faction_id}/reputation/{player_id}", response_model=schemas.ReputationResponse)
def update_reputation(
    faction_id: uuid.UUID,
    player_id: str,
    data: schemas.ReputationUpdate,
    db: Session = Depends(get_db),
    actor_id: str = Depends(get_current_player)
):
    # Only leader/officer can update reputation
    faction = services.FactionService.get_faction(db, faction_id)
    actor = db.scalar(
        select(models.FactionMember).where(
            models.FactionMember.faction_id == faction_id,
            models.FactionMember.player_id == actor_id
        )
    )
    if not actor or actor.role not in [models.MemberRole.LEADER, models.MemberRole.OFFICER]:
        raise HTTPException(status_code=403, detail="Insufficient permissions")
    rep = services.FactionService.update_reputation(db, faction_id, player_id, data.value)
    return rep

@router.get("/{faction_id}/reputation/{player_id}", response_model=schemas.ReputationResponse)
def get_reputation(
    faction_id: uuid.UUID,
    player_id: str,
    db: Session = Depends(get_db)
):
    rep = services.FactionService.get_reputation(db, faction_id, player_id)
    return rep

@router.put("/{faction_id}/diplomacy/{other_faction_id}", response_model=schemas.DiplomacyResponse)
def set_diplomacy(
    faction_id: uuid.UUID,
    other_faction_id: uuid.UUID,
    data: schemas.DiplomacyUpdate,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    diplomacy = services.FactionService.set_diplomacy(
        db, faction_id, other_faction_id, data.status, player_id
    )
    return diplomacy

@router.get("/{faction_id}/diplomacy/{other_faction_id}", response_model=schemas.DiplomacyResponse)
def get_diplomacy(
    faction_id: uuid.UUID,
    other_faction_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    diplomacy = services.FactionService.get_diplomacy(db, faction_id, other_faction_id)
    return diplomacy

@router.post("/{faction_id}/territories", response_model=schemas.TerritoryResponse, status_code=201)
def claim_territory(
    faction_id: uuid.UUID,
    data: schemas.TerritoryCreate,
    db: Session = Depends(get_db),
    player_id: str = Depends(get_current_player)
):
    territory = services.FactionService.claim_territory(db, faction_id, data, player_id)
    return territory

@router.get("/{faction_id}/territories", response_model=List[schemas.TerritoryResponse])
def list_territories(
    faction_id: uuid.UUID,
    db: Session = Depends(get_db)
):
    territories = services.FactionService.list_territories(db, faction_id)
    return territories