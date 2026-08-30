from fastapi import APIRouter, Depends, HTTPException, Query, Request, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from .. import schemas, models
from ..dependencies import get_db, get_current_user
from ..services.chat_service import ChatService
from ..services.rate_limit import limiter
from ..services.websocket_manager import manager
from slowapi.errors import RateLimitExceeded
from fastapi.responses import JSONResponse
import json

router = APIRouter(prefix="/chat", tags=["chat"])

@router.post("/send", response_model=schemas.MessageOut)
@limiter.limit("10/minute")
def send_message(
    request: Request,
    message: schemas.MessageCreate,
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    # Validate channel membership (mock - in production check with world_server)
    if message.channel_type != schemas.ChannelType.GLOBAL:
        if not message.channel_id:
            raise HTTPException(status_code=400, detail="channel_id required for zone/party")
        # Mock: assume user is in that zone/party
    service = ChatService(db)
    msg = service.send_message(user_id, message)
    # Broadcast to WebSocket subscribers
    channel_key = f"{message.channel_type.value}:{message.channel_id or 'global'}"
    import asyncio
    asyncio.create_task(manager.broadcast_to_channel(channel_key, msg.model_dump_json()))
    return msg

@router.get("/history", response_model=schemas.HistoryResponse)
def get_history(
    channel_type: schemas.ChannelType,
    channel_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
    before: int | None = Query(None, description="Message ID cursor"),
    db: Session = Depends(get_db),
    user_id: str = Depends(get_current_user),
):
    service = ChatService(db)
    messages, next_cursor = service.get_history(channel_type, channel_id, limit, before)
    return {"messages": messages, "next_cursor": next_cursor}

@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    channel: str = Query(..., description="Channel key like 'global' or 'zone:123'"),
    token: str = Query(...),
):
    # Authenticate user (mock)
    if not token:
        await websocket.close(code=1008)
        return
    user_id = f"user_{token[:8]}"
    # Validate channel format
    if channel not in ["global"] and not channel.startswith(("zone:", "party:")):
        await websocket.close(code=1008, reason="Invalid channel")
        return
    await manager.connect(websocket, channel)
    try:
        while True:
            data = await websocket.receive_text()
            # For now, just echo; real implementation would handle subscription changes
            await websocket.send_text(f"Echo: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket, channel)