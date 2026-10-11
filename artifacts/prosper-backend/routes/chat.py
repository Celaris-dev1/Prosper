""""
Chat Route — Prosper v5.51
============================
Unified chat endpoint that supports:
1. Normal chat (LLM only) - existing functionality
2. Direct tool calls (/tool_name {args}) - NEW
3. Auto tool-calling (LLM + MCP tools) - NEW
4. Session management - existing

Endpoints:
POST /chat — Casual chat (existing, SSE streaming)
POST /chat/send — Send message, get response (NEW, supports tools)
GET /chat/sessions — List all chat sessions (existing)
POST /chat/sessions — Create new chat session (existing)
GET /chat/sessions/{chat_id} — Get chat session (existing)
PUT /chat/sessions/{chat_id} — Update chat session (existing)
DELETE /chat/sessions/{chat_id} — Delete chat session (existing)
GET /chat/history — Get chat history (NEW)
DELETE /chat/history — Clear chat history (NEW)
GET /chat/tools — List all available MCP tools (NEW)
"""
import json
import os
from core.paths import DATA_ROOT
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from core.llm import llm_call
from core.mcp_registry import get_registry
from core.mcp_tool_bridge import tool_call_loop
from core.chat_store import get_chat_store

router = APIRouter()

# ── In-memory command chat history ────────────────────────────────────────────
_COMMAND_CHAT_HISTORY: List[Dict[str, Any]] = []
_HISTORY_FILE = os.getenv("PROSPER_CHAT_HISTORY", f"{DATA_ROOT}/chat_command_history.json")
_MAX_HISTORY = int(os.getenv("PROSPER_CHAT_MAX_HISTORY", "1000"))


def _load_command_history() -> List[Dict[str, Any]]:
    """Load command chat history from disk."""
    global _COMMAND_CHAT_HISTORY
    if os.path.exists(_HISTORY_FILE):
        try:
            with open(_HISTORY_FILE, "r", encoding="utf-8") as f:
                _COMMAND_CHAT_HISTORY = json.load(f)
        except Exception as e:
            print(f"[Chat] Failed to load history: {e}")
            _COMMAND_CHAT_HISTORY = []
    return _COMMAND_CHAT_HISTORY


def _save_command_history() -> None:
    """Save command chat history to disk."""
    try:
        os.makedirs(os.path.dirname(_HISTORY_FILE) or "/", exist_ok=True)
        with open(_HISTORY_FILE, "w", encoding="utf-8") as f:
            json.dump(_COMMAND_CHAT_HISTORY[-_MAX_HISTORY:], f, indent=2)
    except Exception as e:
        print(f"[Chat] Failed to save history: {e}")


def _add_to_command_history(role: str, content: str, tool_name: Optional[str] = None,
                            tool_args: Optional[dict] = None, response: Optional[str] = None) -> str:
    """Add a message to command history. Returns message_id."""
    msg_id = str(uuid.uuid4())
    entry = {
        "id": msg_id,
        "role": role,
        "content": content,
        "tool_name": tool_name,
        "tool_args": tool_args,
        "response": response,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    _COMMAND_CHAT_HISTORY.append(entry)
    _save_command_history()
    return msg_id


# ── Command parser ─────────────────────────────────────────────────────────────

def parse_command(message: str) -> Optional[Dict[str, Any]]:
    """
    Parse a command message starting with /.
    Returns: {"tool_name": str, "args": dict} or None

    Examples:
    /design__generate_landing_page {"title": "My Game"}
    /fetch__fetch_url {"url": "https://example.com"}
    /filesystem__read_file path=/data/test.txt
    """
    if not message or not message.strip().startswith("/"):
        return None

    msg = message.strip()
    if msg == "/":
        return None

    # Remove leading /
    cmd = msg[1:]

    # Split on first space to separate tool_name from args
    parts = cmd.split(" ", 1)
    tool_name = parts[0]

    if len(parts) == 1:
        return {"tool_name": tool_name, "args": {}}

    args_str = parts[1].strip()

    # Try JSON first
    try:
        args = json.loads(args_str)
        if isinstance(args, dict):
            return {"tool_name": tool_name, "args": args}
    except json.JSONDecodeError:
        pass

    # Try simple key=value pairs
    args_dict: Dict[str, Any] = {}
    for pair in args_str.split("&"):
        pair = pair.strip()
        if not pair:
            continue
        if "=" in pair:
            key, value = pair.split("=", 1)
            args_dict[key.strip()] = value.strip()
        else:
            args_dict["arg"] = pair

    return {"tool_name": tool_name, "args": args_dict}


# ── Request models ──────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    """Original chat request for SSE streaming."""
    message: str
    chat_id: Optional[str] = None


class ChatMessage(BaseModel):
    """Message model for session management."""
    role: str
    content: str


class ChatSession(BaseModel):
    """Chat session model."""
    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int


class CommandChatMessage(BaseModel):
    """Message sent to command chat endpoint."""
    message: str
    mode: str = "auto"  # "chat" | "tool" | "auto"
    tool_name: Optional[str] = None
    tool_args: Optional[Dict[str, Any]] = None
    use_mcp: bool = True
    session_id: Optional[str] = None
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = None


class CommandChatResponse(BaseModel):
    """Response from command chat endpoint."""
    response: str
    type: str  # "llm_plain" | "llm_with_tools" | "tool_result" | "error"
    message_id: str
    tool_name: Optional[str] = None
    tool_args: Optional[Dict[str, Any]] = None
    tool_result: Optional[str] = None
    history_count: int = 0


# ── Original SSE chat endpoint (unchanged) ────────────────────────────────────

@router.post("", summary="Casual chat — free-form conversation")
async def chat(req: ChatRequest, request: Request):
    """Send a message and get SSE-streamed response."""
    store = get_chat_store()

    chat_id = req.chat_id
    if not chat_id:
        title = req.message[:50] + "..." if len(req.message) > 50 else req.message
        chat_id = store.create_chat(title=title)

    store.add_message(chat_id, "user", req.message)

    chat_obj = store.get_chat(chat_id)
    if not chat_obj:
        raise HTTPException(status_code=404, detail="Chat not found")

    recent_messages = chat_obj["messages"][-10:]
    context = [{"role": m["role"], "content": m["content"]} for m in recent_messages]

    response = await llm_call(
        req.message,
        system=None,
        mode="default",
        context=context[:-1] if len(context) > 1 else None,
    )

    store.add_message(chat_id, "assistant", response)

    async def event_stream():
        payload = {"response": response, "chat_id": chat_id, "title": chat_obj["title"]}
        yield f"data: {json.dumps(payload)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


# ── Chat Session Management (unchanged) ───────────────────────────────────────

@router.post("/sessions", summary="Create new chat session")
async def create_session(title: str = "New Chat"):
    """Create a new empty chat session."""
    store = get_chat_store()
    chat_id = store.create_chat(title=title)
    return {"id": chat_id, "chat_id": chat_id, "title": title}


@router.get("/sessions", summary="List all chat sessions")
async def list_sessions():
    """List all chat sessions sorted by most recent."""
    store = get_chat_store()
    chats = store.list_chats()
    return {"sessions": chats, "count": len(chats)}


@router.get("/sessions/{chat_id}", summary="Get chat session with messages")
async def get_session(chat_id: str):
    """Get a specific chat session with all its messages."""
    store = get_chat_store()
    chat = store.get_chat(chat_id)
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.put("/sessions/{chat_id}", summary="Update chat session")
async def update_session(chat_id: str, messages: List[ChatMessage], title: Optional[str] = None):
    """Update a chat session's messages and optionally title."""
    store = get_chat_store()
    message_dicts = [m.model_dump() for m in messages]
    success = store.update_chat(chat_id, message_dicts, title=title)
    if not success:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"status": "updated"}


@router.delete("/sessions/{chat_id}", summary="Delete chat session")
async def delete_session(chat_id: str):
    """Delete a chat session permanently."""
    store = get_chat_store()
    success = store.delete_chat(chat_id)
    if not success:
        raise HTTPException(status_code=404, detail="Chat not found")
    return {"status": "deleted"}


# ── NEW: Command Chat with MCP Tools ──────────────────────────────────────────

@router.post("/send", response_model=CommandChatResponse,
             summary="Send message with MCP tool support")
async def send_chat_message(req: CommandChatMessage) -> CommandChatResponse:
    """
    Send a message to chat. Supports:
    - Normal chat: mode="chat" or mode="auto" with use_mcp=False
    - Direct tool call: mode="tool" with tool_name
    - Auto tool-calling: mode="auto" with use_mcp=True (default)
    - Command syntax: /tool_name {args} automatically detected
    """
    registry = get_registry()

    # Add user message to history
    msg_id = _add_to_command_history(
        role="user",
        content=req.message,
        tool_name=req.tool_name,
        tool_args=req.tool_args
    )

    try:
        # ── Direct tool call mode ─────────────────────────────────────────────
        if req.mode == "tool" and req.tool_name:
            tool_result = await registry.call_tool(req.tool_name, req.tool_args or {})
            _add_to_command_history(
                role="assistant",
                content=tool_result,
                tool_name=req.tool_name,
                tool_args=req.tool_args,
                response=tool_result
            )
            return CommandChatResponse(
                response=tool_result,
                type="tool_result",
                message_id=msg_id,
                tool_name=req.tool_name,
                tool_args=req.tool_args,
                tool_result=tool_result,
                history_count=len(_COMMAND_CHAT_HISTORY)
            )

        # ── Check for command syntax (/tool_name) ────────────────────────────
        if req.mode != "chat":
            parsed = parse_command(req.message)
            if parsed:
                req.tool_name = parsed["tool_name"]
                req.tool_args = parsed["args"]
                req.mode = "tool"

        # Now handle as direct tool call
        if req.mode == "tool" and req.tool_name:
            tool_result = await registry.call_tool(req.tool_name, req.tool_args or {})
            _add_to_command_history(
                role="assistant",
                content=tool_result,
                tool_name=req.tool_name,
                tool_args=req.tool_args,
                response=tool_result
            )
            return CommandChatResponse(
                response=tool_result,
                type="tool_result",
                message_id=msg_id,
                tool_name=req.tool_name,
                tool_args=req.tool_args,
                tool_result=tool_result,
                history_count=len(_COMMAND_CHAT_HISTORY)
            )

        # ── LLM with MCP tools (auto mode) ───────────────────────────────────
        if req.use_mcp and registry.connected_count() > 0:
            result = await tool_call_loop(
                prompt=req.message,
                mode="chat",
                temperature=req.temperature,
                max_tokens=req.max_tokens,
                job_id=req.session_id
            )
            _add_to_command_history(
                role="assistant",
                content=result,
                tool_name=None,
                tool_args=None,
                response=result
            )
            return CommandChatResponse(
                response=result,
                type="llm_with_tools",
                message_id=msg_id,
                history_count=len(_COMMAND_CHAT_HISTORY)
            )

        # ── Plain LLM chat (no tools) ────────────────────────────────────────
        result = await llm_call(
            req.message,
            mode="chat",
            temperature=req.temperature,
            max_tokens=req.max_tokens
        )
        _add_to_command_history(
            role="assistant",
            content=result,
            tool_name=None,
            tool_args=None,
            response=result
        )
        return CommandChatResponse(
            response=result,
            type="llm_plain",
            message_id=msg_id,
            history_count=len(_COMMAND_CHAT_HISTORY)
        )

    except Exception as e:
        error_msg = f"Error: {str(e)}"
        _add_to_command_history(
            role="assistant",
            content=error_msg,
            tool_name=req.tool_name,
            tool_args=req.tool_args,
            response=error_msg
        )
        return CommandChatResponse(
            response=error_msg,
            type="error",
            message_id=msg_id,
            tool_name=req.tool_name,
            tool_args=req.tool_args,
            history_count=len(_COMMAND_CHAT_HISTORY)
        )


@router.get("/history", summary="Get command chat history")
async def get_chat_history(limit: int = 100, session_id: Optional[str] = None) -> Dict[str, Any]:
    """Get command chat history."""
    history = _COMMAND_CHAT_HISTORY[-limit:] if limit else _COMMAND_CHAT_HISTORY
    return {
        "history": history,
        "count": len(history),
        "total": len(_COMMAND_CHAT_HISTORY)
    }


@router.delete("/history", summary="Clear command chat history")
async def clear_chat_history(session_id: Optional[str] = None) -> Dict[str, Any]:
    """Clear command chat history."""
    global _COMMAND_CHAT_HISTORY
    old_count = len(_COMMAND_CHAT_HISTORY)
    _COMMAND_CHAT_HISTORY = []
    _save_command_history()
    return {
        "ok": True,
        "cleared": old_count
    }


@router.get("/tools", summary="List all available MCP tools")
async def list_chat_tools() -> Dict[str, Any]:
    """List all available tools that can be called from chat."""
    registry = get_registry()
    tools = registry.all_tools()
    return {
        "tools": [
            {
                "name": t["name"],
                "description": t.get("description", ""),
                "server": t.get("_server", ""),
                "original_name": t.get("_tool", "")
            }
            for t in tools
        ],
        "count": len(tools),
        "connected_servers": registry.connected_count()
    }


# ── Load history on startup ────────────────────────────────────────────────────
_load_command_history()
