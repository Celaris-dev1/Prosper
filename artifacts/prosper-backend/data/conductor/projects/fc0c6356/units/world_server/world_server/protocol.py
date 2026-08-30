"""Message protocol definitions for Sky Colony Defense world server."""
from enum import Enum
from typing import Any, Dict


class MessageType(str, Enum):
    """All message types exchanged between client and server."""
    # Client -> Server
    JOIN_ROOM = "join_room"
    LEAVE_ROOM = "leave_room"
    PLAYER_ACTION = "player_action"
    PING = "ping"
    # Server -> Client
    ROOM_STATE = "room_state"
    ENTITY_UPDATE = "entity_update"
    PLAYER_JOINED = "player_joined"
    PLAYER_LEFT = "player_left"
    ERROR = "error"
    PONG = "pong"


class ErrorCode(str, Enum):
    """Error codes for server responses."""
    AUTH_FAILED = "auth_failed"
    ROOM_NOT_FOUND = "room_not_found"
    ROOM_FULL = "room_full"
    INVALID_MESSAGE = "invalid_message"
    RATE_LIMITED = "rate_limited"
    INTERNAL = "internal"


def make_message(msg_type: MessageType, data: Dict[str, Any] = None) -> Dict[str, Any]:
    """Create a standard message envelope."""
    return {
        "type": msg_type.value,
        "data": data or {}
    }


def parse_message(raw: str) -> Dict[str, Any]:
    """Parse a raw JSON string into a message dict. Raises ValueError on invalid JSON."""
    import json
    try:
        msg = json.loads(raw)
    except json.JSONDecodeError:
        raise ValueError("Invalid JSON")
    if not isinstance(msg, dict) or "type" not in msg:
        raise ValueError("Missing 'type' field")
    if msg["type"] not in [t.value for t in MessageType]:
        raise ValueError(f"Unknown message type: {msg['type']}")
    if "data" in msg and not isinstance(msg["data"], dict):
        raise ValueError("'data' must be an object")
    return msg