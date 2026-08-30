from pydantic import BaseModel, Field, validator

class MessageCreate(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=64)
    content: str = Field(..., min_length=1, max_length=1000)

    @validator('content')
    def content_not_blank(cls, v):
        if not v.strip():
            raise ValueError('content cannot be blank')
        return v.strip()

class Message(BaseModel):
    id: int
    room_id: str
    user_id: str
    content: str
    timestamp: float