from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from auth_server import get_current_user
from persistence_layer import get_db
from models import Faction, FactionMember, Reputation, Diplomacy, Territory
from schemas import (
    DiplomacyResponse,
    DiplomacyUpdate,
    FactionCreate,
    FactionMemberResponse,
    FactionResponse,
    FactionUpdate,
    ReputationResponse,
    ReputationUpdate,
    TerritoryClaim,
    TerritoryResponse,
)
from services import (
    claim_territory,
    create_faction,
    delete_faction,
    join_faction,
    leave_faction,
    promote_member,
    release_territory,
    set_diplomacy,
    set_reputation,
    update_faction,
)

router = APIRouter(prefix="/factions", tags=["factions"])
limiter = Limiter(key_func=get_remote_address)


@router.post("", response_model=FactionResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("5/minute")
def create_faction_endpoint(
    data: FactionCreate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return create_faction(db, current_user, data)


@router.get("/{faction_id}", response_model=FactionResponse)
@limiter.limit("30/minute")
def get_faction(
    faction_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    faction = db.get(Faction, faction_id)
    if not faction:
        raise HTTPException(status_code=404, detail="Faction not found")
    return faction


@router.patch("/{faction_id}", response_model=FactionResponse)
@limiter.limit("10/minute")
def update_faction_endpoint(
    faction_id: int,
    data: FactionUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return update_faction(db, faction_id, current_user, data)


@router.delete("/{faction_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("5/minute")
def delete_faction_endpoint(
    faction_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    delete_faction(db, faction_id, current_user)


@router.post("/{faction_id}/join", response_model=FactionMemberResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def join_faction_endpoint(
    faction_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return join_faction(db, faction_id, current_user)


@router.post("/{faction_id}/leave", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("10/minute")
def leave_faction_endpoint(
    faction_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    leave_faction(db, faction_id, current_user)


@router.post("/{faction_id}/promote/{target_user_id}", response_model=FactionMemberResponse)
@limiter.limit("10/minute")
def promote_member_endpoint(
    faction_id: int,
    target_user_id: int,
    new_role: str,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return promote_member(db, faction_id, current_user, target_user_id, new_role)


@router.put("/{faction_id}/reputation/{other_faction_id}", response_model=ReputationResponse)
@limiter.limit("10/minute")
def set_reputation_endpoint(
    faction_id: int,
    other_faction_id: int,
    data: ReputationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return set_reputation(db, faction_id, other_faction_id, current_user, data)


@router.put("/{faction_id}/diplomacy/{other_faction_id}", response_model=DiplomacyResponse)
@limiter.limit("10/minute")
def set_diplomacy_endpoint(
    faction_id: int,
    other_faction_id: int,
    data: DiplomacyUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return set_diplomacy(db, faction_id, other_faction_id, current_user, data)


@router.post("/{faction_id}/territories", response_model=TerritoryResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/minute")
def claim_territory_endpoint(
    faction_id: int,
    data: TerritoryClaim,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    return claim_territory(db, faction_id, current_user, data)


@router.delete("/{faction_id}/territories/{territory_id}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("10/minute")
def release_territory_endpoint(
    faction_id: int,
    territory_id: int,
    request: Request,
    db: Session = Depends(get_db),
    current_user: int = Depends(get_current_user),
):
    release_territory(db, faction_id, territory_id, current_user)