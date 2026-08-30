from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum

class ChannelType(str, Enum):
    GLOBAL = "global"
    ZONE = "zone"
    PARTY = "party"

class MessageCreate(BaseModel):
    channel_type: ChannelType
    channel_id: str | None = None
    content: str = Field(..., min_length=1, max_length=500)

class MessageOut(BaseModel):
    id: int
    user_id: str
    channel_type: ChannelType
    channel_id: str | None
    content: str
    created_at: datetime

    class Config:
        from_attributes = True

class HistoryResponse(BaseModel):
    messages: list[MessageOut]
    next_cursor: int | None = None