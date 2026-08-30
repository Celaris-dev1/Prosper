from fastapi import FastAPI, HTTPException, Depends, Header
from pydantic import BaseModel
from typing import Optional, List
from .db import ChannelType, Message, init_db
from .services import ChatService, RateLimitExceeded

app = FastAPI(title="Celaris Chat Service")

# Initialize DB on startup
@app.on_event("startup")
def on_startup():
    init_db()

# Dependencies
def get_current_user(authorization: str = Header(...)):
    # TODO: Replace with actual auth validation from auth_server
    # For now, parse token as "user_id:signature" (mock)
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = authorization.split(" ")[1]
    # Mock: token is just user_id
    # In real implementation, verify JWT and extract user_id
    user_id = token  # For demo, token is user_id
    return {"user_id": user_id}

# Schemas
class SendMessageRequest(BaseModel):
    channel_type: ChannelType
    channel_id: Optional[str] = None
    content: str

class SendMessageResponse(BaseModel):
    message: Message

class HistoryResponse(BaseModel):
    messages: List[Message]

# Endpoints
@app.post("/chat/send", response_model=SendMessageResponse)
def send_message(req: SendMessageRequest, user: dict = Depends(get_current_user)):
    service = ChatService()
    try:
        msg = service.send_message(user["user_id"], req.channel_type, req.channel_id, req.content)
        return SendMessageResponse(message=msg)
    except RateLimitExceeded as e:
        raise HTTPException(status_code=429, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/chat/history", response_model=HistoryResponse)
def get_history(channel_type: ChannelType, channel_id: Optional[str] = None, limit: int = 50, user: dict = Depends(get_current_user)):
    service = ChatService()
    try:
        messages = service.get_history(channel_type, channel_id, limit)
        return HistoryResponse(messages=messages)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))