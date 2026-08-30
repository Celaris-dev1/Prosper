from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from .chat_manager import ChatManager
from .chat_models import Message, MessageCreate
import asyncio
import json

app = FastAPI(title="Chat Service", version="1.0.0")
manager = ChatManager()

@app.post("/rooms/{room_id}/messages", response_model=Message)
async def send_message(room_id: str, msg: MessageCreate):
    if not room_id or not room_id.strip():
        raise HTTPException(status_code=400, detail="room_id cannot be empty")
    try:
        message = await manager.send_message(room_id, msg)
    except PermissionError as e:
        raise HTTPException(status_code=429, detail=str(e))
    return message

@app.get("/rooms/{room_id}/messages", response_model=list[Message])
async def get_messages(room_id: str, limit: int = Query(50, ge=1, le=100)):
    if not room_id or not room_id.strip():
        raise HTTPException(status_code=400, detail="room_id cannot be empty")
    messages = await manager.get_messages(room_id, limit)
    return messages

@app.websocket("/ws/{room_id}")
async def websocket_endpoint(websocket: WebSocket, room_id: str):
    if not room_id or not room_id.strip():
        await websocket.close(code=1008, reason="Invalid room_id")
        return
    await websocket.accept()
    queue = await manager.connect(room_id)
    send_task = asyncio.create_task(ws_send_loop(websocket, queue))
    receive_task = asyncio.create_task(ws_receive_loop(websocket, room_id, manager))
    try:
        done, pending = await asyncio.wait({send_task, receive_task}, return_when=asyncio.FIRST_COMPLETED)
        for task in pending:
            task.cancel()
    finally:
        await manager.disconnect(room_id, queue)

async def ws_send_loop(websocket: WebSocket, queue: asyncio.Queue):
    try:
        while True:
            message = await queue.get()
            await websocket.send_json(message.dict())
    except WebSocketDisconnect:
        pass
    except asyncio.CancelledError:
        pass

async def ws_receive_loop(websocket: WebSocket, room_id: str, manager: ChatManager):
    try:
        while True:
            data = await websocket.receive_text()
            try:
                payload = json.loads(data)
                msg = MessageCreate(**payload)
                await manager.send_message(room_id, msg)
            except Exception as e:
                await websocket.send_json({"error": str(e)})
    except WebSocketDisconnect:
        pass
    except asyncio.CancelledError:
        pass