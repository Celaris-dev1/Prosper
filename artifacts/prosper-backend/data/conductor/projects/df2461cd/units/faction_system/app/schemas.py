from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from app.models import FactionType, MemberRole, DiplomacyStatus

class FactionCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_\- ]+$")
    type: FactionType
    parent_id: Optional[int] = None

class FactionResponse(BaseModel):
    id: int
    name: str
    type: FactionType
    parent_id: Optional[int]
    member_count: int = 0
    model_config = ConfigDict(from_attributes=True)

class MemberResponse(BaseModel):
    player_id: int
    role: MemberRole
    joined_at: str
    model_config = ConfigDict(from_attributes=True)

class DiplomacyUpdate(BaseModel):
    other_faction_id: int
    status: DiplomacyStatus

class DiplomacyResponse(BaseModel):
    faction_id: int
    other_faction_id: int
    status: DiplomacyStatus
    model_config = ConfigDict(from_attributes=True)

class TerritoryClaim(BaseModel):
    system_name: str = Field(..., min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_\- ]+$")

class TerritoryResponse(BaseModel):
    id: int
    faction_id: int
    system_name: str
    claimed_at: str
    model_config = ConfigDict(from_attributes=True)

class ReputationUpdate(BaseModel):
    player_id: int
    faction_id: int
    delta: float = Field(..., ge=-100, le=100)

class ReputationResponse(BaseModel):
    player_id: int
    faction_id: int
    value: float
    model_config = ConfigDict(from_attributes=True)