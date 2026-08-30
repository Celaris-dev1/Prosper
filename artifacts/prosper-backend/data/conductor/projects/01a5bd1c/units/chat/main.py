from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from typing import Optional
from models import MessageCreate, MessageList
from chat import ChatManager
import time
from collections import defaultdict

app = FastAPI(title="Chat Service", version="1.0.0")

RATE_LIMIT_WINDOW = 60
RATE_LIMIT_MAX = 100
_rate_limiter = defaultdict(list)

def rate_limit(request: Request):
    ip = request.client.host
    now = time.time()
    _rate_limiter[ip] = [t for t in _rate_limiter[ip] if now - t < RATE_LIMIT_WINDOW]
    if len(_rate_limiter[ip]) >= RATE_LIMIT_MAX:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")
    _rate_limiter[ip].append(now)

chat_manager = ChatManager()

@app.middleware("http")
async def add_rate_limit(request: Request, call_next):
    try:
        rate_limit(request)
    except HTTPException as e:
        return JSONResponse(status_code=e.status_code, content={"detail": e.detail})
    response = await call_next(request)
    return response

@app.post("/rooms/{room}/messages", response_model=Message, status_code=201)
def send_message(room: str, message: MessageCreate):
    if not room or not room.strip():
        raise HTTPException(status_code=400, detail="Room name cannot be empty")
    room = room.strip()
    return chat_manager.send_message(room, message)

@app.get("/rooms/{room}/messages", response_model=MessageList)
def get_messages(room: str, limit: int = 50, before: Optional[int] = None):
    if not room or not room.strip():
        raise HTTPException(status_code=400, detail="Room name cannot be empty")
    room = room.strip()
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 100")
    messages = chat_manager.get_messages(room, limit=limit, before=before)
    last_id = chat_manager.get_last_id(room)
    next_before = None
    if messages and last_id is not None and messages[-1].id != last_id:
        next_before = messages[-1].id
    return MessageList(messages=messages, next_before=next_before)

@app.get("/health")
def health():
    return {"status": "ok"}