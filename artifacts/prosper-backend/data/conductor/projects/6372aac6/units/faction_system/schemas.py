from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from models import DiplomacyStatus, FactionType


class FactionCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    faction_type: FactionType = FactionType.GUILD
    parent_id: Optional[int] = None


class FactionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    faction_type: Optional[FactionType] = None
    parent_id: Optional[int] = None


class FactionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: Optional[str]
    faction_type: FactionType
    parent_id: Optional[int]
    created_at: datetime
    updated_at: datetime


class FactionMemberResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    faction_id: int
    user_id: int
    role: str
    joined_at: datetime


class ReputationUpdate(BaseModel):
    value: float = Field(..., ge=-100.0, le=100.0)


class ReputationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    faction_id: int
    other_faction_id: int
    value: float
    updated_at: datetime


class DiplomacyUpdate(BaseModel):
    status: DiplomacyStatus


class DiplomacyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    faction_id: int
    other_faction_id: int
    status: DiplomacyStatus
    updated_at: datetime


class TerritoryClaim(BaseModel):
    system_id: int = Field(..., gt=0)
    planet_id: Optional[int] = Field(None, gt=0)


class TerritoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    faction_id: int
    system_id: int
    planet_id: Optional[int]
    claimed_at: datetime