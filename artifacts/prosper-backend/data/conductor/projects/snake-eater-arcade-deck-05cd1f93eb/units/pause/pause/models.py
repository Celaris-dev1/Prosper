from pydantic import BaseModel, Field
from datetime import datetime

class PauseRequest(BaseModel):
    game_id: str = Field(..., min_length=1, max_length=128)
    paused: bool

class PauseStatus(BaseModel):
    game_id: str
    paused: bool
    updated_at: datetime