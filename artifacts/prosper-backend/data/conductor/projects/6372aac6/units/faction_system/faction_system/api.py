from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from .models import DiplomacyState, FactionType
from .services import FactionService


# --- Pydantic schemas ---
class FactionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    type: FactionType = FactionType.GUILD
    parent_id: Optional[int] = None


class FactionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    type: Optional[FactionType] = None
    parent_id: Optional[int] = None


class FactionOut(BaseModel):
    id: int
    name: str
    description: Optional[str]
    type: FactionType
    parent_id: Optional[int]

    class Config:
        from_attributes = True


class ReputationUpdate(BaseModel):
    player_id: int
    faction_id: int
    value: int = Field(..., ge=-1000, le=1000)


class ReputationOut(BaseModel):
    player_id: int
    faction_id: int
    value: int

    class Config:
        from_attributes = True


class DiplomacyUpdate(BaseModel):
    source_faction_id: int
    target_faction_id: int
    state: DiplomacyState


class DiplomacyOut(BaseModel):
    source_faction_id: int
    target_faction_id: int
    state: DiplomacyState

    class Config:
        from_attributes = True


class TerritoryAssign(BaseModel):
    territory_id: int
    faction_id: int
    control_level: int = Field(0, ge=0)


class TerritoryOut(BaseModel):
    territory_id: int
    faction_id: int
    control_level: int

    class Config:
        from_attributes = True


# --- Router ---
router = APIRouter(prefix="/factions", tags=["factions"])


def get_db():
    # This will be overridden in main.py with a real session dependency.
    raise NotImplementedError("DB session dependency must be injected")


def get_service(db: Session = Depends(get_db)) -> FactionService:
    return FactionService(db)


# --- Faction endpoints ---
@router.post("", response_model=FactionOut, status_code=status.HTTP_201_CREATED)
def create_faction(
    payload: FactionCreate,
    service: FactionService = Depends(get_service),
):
    return service.create_faction(
        name=payload.name,
        description=payload.description,
        type=payload.type,
        parent_id=payload.parent_id,
    )


@router.get("", response_model=list[FactionOut])
def list_factions(
    type: Optional[FactionType] = None,
    service: FactionService = Depends(get_service),
):
    return service.list_factions(type=type)


@router.get("/{faction_id}", response_model=FactionOut)
def get_faction(
    faction_id: int,
    service: FactionService = Depends(get_service),
):
    faction = service.get_faction(faction_id)
    if not faction:
        raise HTTPException(status_code=404, detail="Faction not found")
    return faction


@router.patch("/{faction_id}", response_model=FactionOut)
def update_faction(
    faction_id: int,
    payload: FactionUpdate,
    service: FactionService = Depends(get_service),
):
    faction = service.update_faction(
        faction_id,
        name=payload.name,
        description=payload.description,
        type=payload.type,
        parent_id=payload.parent_id,
    )
    if not faction:
        raise HTTPException(status_code=404, detail="Faction not found")
    return faction


@router.delete("/{faction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_faction(
    faction_id: int,
    service: FactionService = Depends(get_service),
):
    if not service.delete_faction(faction_id):
        raise HTTPException(status_code=404, detail="Faction not found")
    return None


# --- Reputation endpoints ---
@router.put("/reputation", response_model=ReputationOut)
def set_reputation(
    payload: ReputationUpdate,
    service: FactionService = Depends(get_service),
):
    return service.set_reputation(
        player_id=payload.player_id,
        faction_id=payload.faction_id,
        value=payload.value,
    )


@router.get("/reputation/{player_id}/{faction_id}", response_model=ReputationOut)
def get_reputation(
    player_id: int,
    faction_id: int,
    service: FactionService = Depends(get_service),
):
    value = service.get_reputation(player_id, faction_id)
    return ReputationOut(player_id=player_id, faction_id=faction_id, value=value)


# --- Diplomacy endpoints ---
@router.put("/diplomacy", response_model=DiplomacyOut)
def set_diplomacy(
    payload: DiplomacyUpdate,
    service: FactionService = Depends(get_service),
):
    return service.set_diplomacy(
        source_faction_id=payload.source_faction_id,
        target_faction_id=payload.target_faction_id,
        state=payload.state,
    )


@router.get("/diplomacy/{source_faction_id}/{target_faction_id}", response_model=DiplomacyOut)
def get_diplomacy(
    source_faction_id: int,
    target_faction_id: int,
    service: FactionService = Depends(get_service),
):
    state = service.get_diplomacy(source_faction_id, target_faction_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Diplomacy not found")
    return DiplomacyOut(
        source_faction_id=source_faction_id,
        target_faction_id=target_faction_id,
        state=state,
    )


# --- Territory endpoints ---
@router.put("/territory", response_model=TerritoryOut)
def assign_territory(
    payload: TerritoryAssign,
    service: FactionService = Depends(get_service),
):
    return service.assign_territory(
        territory_id=payload.territory_id,
        faction_id=payload.faction_id,
        control_level=payload.control_level,
    )


@router.get("/territory/{territory_id}", response_model=TerritoryOut)
def get_territory(
    territory_id: int,
    service: FactionService = Depends(get_service),
):
    tc = service.get_territory_control(territory_id)
    if not tc:
        raise HTTPException(status_code=404, detail="Territory control not found")
    return tc