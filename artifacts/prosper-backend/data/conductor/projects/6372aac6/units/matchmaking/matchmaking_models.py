from pydantic import BaseModel, Field
from typing import List, Optional
from enum import Enum

class Region(str, Enum):
    NA = "NA"
    EU = "EU"
    ASIA = "ASIA"
    SA = "SA"
    OCE = "OCE"

class Player(BaseModel):
    player_id: str
    elo: int = 1000
    region: Region
    party_id: Optional[str] = None

class Party(BaseModel):
    party_id: str
    leader_id: str
    member_ids: List[str]
    region: Region
    avg_elo: float

class QueueJoinRequest(BaseModel):
    player_id: str = Field(..., min_length=1, max_length=64)
    region: Region
    party_id: Optional[str] = Field(None, min_length=1, max_length=64)
    elo: Optional[int] = Field(1000, ge=0, le=5000)

class QueueJoinResponse(BaseModel):
    queue_id: str
    status: str = "queued"
    estimated_wait: int = 0

class QueueStatusResponse(BaseModel):
    player_id: str
    in_queue: bool
    position: Optional[int] = None
    match_found: bool = False
    match_id: Optional[str] = None

class MatchAcceptRequest(BaseModel):
    match_id: str
    player_id: str
    accept: bool

class MatchResultRequest(BaseModel):
    match_id: str
    winner_team: int = Field(..., ge=1, le=2)
    scores: dict = Field(..., description="player_id -> score")

class MatchResultResponse(BaseModel):
    updated_elo: dict = Field(..., description="player_id -> new_elo")

class Match(BaseModel):
    match_id: str
    team1: List[str]
    team2: List[str]
    region: Region
    status: str = "pending"  # pending, accepted, declined, completed
    created_at: float
    expires_at: float