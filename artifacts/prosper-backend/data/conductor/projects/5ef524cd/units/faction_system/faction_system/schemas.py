from pydantic import BaseModel, Field, ConfigDict
from typing import Optional
from datetime import datetime
from enum import Enum
import uuid

class FactionType(str, Enum):
    NATION = "nation"
    GUILD = "guild"
    SQUAD = "squad"

class MemberRole(str, Enum):
    LEADER = "leader"
    OFFICER = "officer"
    MEMBER = "member"

class DiplomacyStatus(str, Enum):
    ALLIANCE = "alliance"
    WAR = "war"
    NEUTRAL = "neutral"
    NON_AGGRESSION = "non_aggression"

class FactionCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    type: FactionType
    parent_id: Optional[uuid.UUID] = None
    description: Optional[str] = Field(None, max_length=500)

class FactionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=100)
    description: Optional[str] = Field(None, max_length=500)

class FactionResponse(BaseModel):
    id: uuid.UUID
    name: str
    type: FactionType
    parent_id: Optional[uuid.UUID]
    leader_id: str
    description: Optional[str]
    created_at: datetime
    member_count: int = 0
    territory_count: int = 0

    model_config = ConfigDict(from_attributes=True)

class FactionMemberCreate(BaseModel):
    player_id: str = Field(..., min_length=1, max_length=50)

class FactionMemberResponse(BaseModel):
    id: uuid.UUID
    faction_id: uuid.UUID
    player_id: str
    role: MemberRole
    joined_at: datetime

    model_config = ConfigDict(from_attributes=True)

class ReputationUpdate(BaseModel):
    value: int = Field(..., ge=-1000, le=1000)

class ReputationResponse(BaseModel):
    faction_id: uuid.UUID
    player_id: str
    value: int
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class DiplomacyUpdate(BaseModel):
    status: DiplomacyStatus

class DiplomacyResponse(BaseModel):
    faction_a_id: uuid.UUID
    faction_b_id: uuid.UUID
    status: DiplomacyStatus
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)

class TerritoryCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    location: str = Field(..., min_length=3, max_length=200)

class TerritoryResponse(BaseModel):
    id: uuid.UUID
    name: str
    faction_id: uuid.UUID
    location: str
    claimed_at: datetime

    model_config = ConfigDict(from_attributes=True)

class MessageResponse(BaseModel):
    message: str