from pydantic import BaseModel, Field
from typing import Optional, List

class JoinQueueRequest(BaseModel):
    player_id: str = Field(..., min_length=1, max_length=64)
    party_id: Optional[str] = Field(None, max_length=64)
    region: str = Field(..., min_length=2, max_length=16)
    elo: int = Field(..., ge=0, le=3000)

class LeaveQueueRequest(BaseModel):
    player_id: str = Field(..., min_length=1, max_length=64)

class QueueStatusResponse(BaseModel):
    player_id: str
    in_queue: bool
    region: Optional[str] = None
    elo: Optional[int] = None
    party_id: Optional[str] = None

class MatchResponse(BaseModel):
    match_id: str
    players: List[str]
    region: str
    status: str