"""Data models for the matchmaking service."""
from pydantic import BaseModel, Field, validator
from typing import List, Optional
from enum import Enum


class Region(str, Enum):
    NA = "na"
    EU = "eu"
    ASIA = "asia"
    SA = "sa"
    OCE = "oce"


class GameMode(str, Enum):
    SOLO = "solo"
    DUO = "duo"
    SQUAD = "squad"


class Player(BaseModel):
    """Represents a player in the matchmaking system."""
    id: str
    name: str
    elo: int = Field(ge=0, le=3000, description="ELO rating between 0 and 3000")
    region: Region

    @validator("elo")
    def validate_elo(cls, v):
        if v < 0 or v > 3000:
            raise ValueError("ELO must be between 0 and 3000")
        return v


class Party(BaseModel):
    """Represents a party of players queuing together."""
    id: str
    leader_id: str
    member_ids: List[str]
    region: Region

    @validator("member_ids")
    def validate_members(cls, v):
        if len(v) < 1:
            raise ValueError("Party must have at least one member")
        if len(v) > 4:
            raise ValueError("Party cannot have more than 4 members")
        return v


class MatchRequest(BaseModel):
    """A request to enter the matchmaking queue."""
    request_id: str
    player_id: Optional[str] = None
    party_id: Optional[str] = None
    mode: GameMode
    region: Region

    @validator("player_id", "party_id", always=True)
    def validate_identity(cls, v, values):
        if "player_id" in values and "party_id" in values:
            if values["player_id"] is None and values["party_id"] is None:
                raise ValueError("Either player_id or party_id must be provided")
            if values["player_id"] is not None and values["party_id"] is not None:
                raise ValueError("Cannot provide both player_id and party_id")
        return v


class Match(BaseModel):
    """A formed match between two teams."""
    match_id: str
    team1: List[str]  # player IDs
    team2: List[str]  # player IDs
    region: Region
    mode: GameMode
    created_at: float