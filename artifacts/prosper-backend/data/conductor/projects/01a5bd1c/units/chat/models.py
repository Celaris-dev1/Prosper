from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional

class MessageCreate(BaseModel):
    sender: str = Field(..., min_length=1, max_length=50)
    content: str = Field(..., min_length=1, max_length=2000)

    @field_validator('sender')
    def validate_sender(cls, v):
        if not v.strip():
            raise ValueError('sender cannot be empty')
        return v.strip()

    @field_validator('content')
    def validate_content(cls, v):
        if not v.strip():
            raise ValueError('content cannot be empty')
        return v.strip()

class Message(BaseModel):
    id: int
    room: str
    sender: str
    content: str
    timestamp: datetime

class MessageList(BaseModel):
    messages: list[Message]
    next_before: Optional[int] = None