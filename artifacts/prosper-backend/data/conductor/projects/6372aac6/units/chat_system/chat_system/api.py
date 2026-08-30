"""FastAPI endpoints for the chat system."""
from __future__ import annotations

from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

from .core import ChannelType, ChatService, Message, RateLimitExceeded

app = FastAPI(title="Celaris Chat System", version="1.0.0")

# Global service instance (in production, this would be wired via dependency injection)
chat_service = ChatService()


# --- Pydantic models ---
class SendMessageRequest(BaseModel):
    channel_type: ChannelType
    channel_id: Optional[str] = Field(None, description="Required for zone/party channels")
    content: str = Field(..., min_length=1, max_length=500)


class MessageResponse(BaseModel):
    id: str
    channel_type: ChannelType
    channel_id: Optional[str]
    sender_id: str
    content: str
    timestamp: float


class HistoryResponse(BaseModel):
    messages: list[MessageResponse]


# --- Dependencies ---
def get_current_user(x_user_id: str = Header(..., alias="X-User-ID")) -> str:
    """Mock authentication: extract user ID from header."""
    if not x_user_id:
        raise HTTPException(status_code=401, detail="Missing user ID")
    return x_user_id


# --- Endpoints ---
@app.post("/chat/send", response_model=MessageResponse, status_code=201)
def send_message(
    request: SendMessageRequest,
    user_id: str = Depends(get_current_user),
) -> MessageResponse:
    """Send a chat message to a channel."""
    try:
        message = chat_service.send_message(
            sender_id=user_id,
            channel_type=request.channel_type,
            channel_id=request.channel_id,
            content=request.content,
        )
    except RateLimitExceeded:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return MessageResponse(
        id=message.id,
        channel_type=message.channel_type,
        channel_id=message.channel_id,
        sender_id=message.sender_id,
        content=message.content,
        timestamp=message.timestamp,
    )


@app.get("/chat/history", response_model=HistoryResponse)
def get_history(
    channel_type: ChannelType,
    channel_id: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=100),
    user_id: str = Depends(get_current_user),
) -> HistoryResponse:
    """Retrieve message history for a channel."""
    messages = chat_service.get_history(channel_type, channel_id, limit)
    return HistoryResponse(
        messages=[
            MessageResponse(
                id=m.id,
                channel_type=m.channel_type,
                channel_id=m.channel_id,
                sender_id=m.sender_id,
                content=m.content,
                timestamp=m.timestamp,
            )
            for m in messages
        ]
    )


# For local development: python -m chat_system.api
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)