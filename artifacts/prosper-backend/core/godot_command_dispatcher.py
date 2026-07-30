"""
core/godot_command_dispatcher.py
==================================
Dispatches commands from the Prosper backend to the Godot editor plugin
over the existing WebSocket connection in routes/godot.py.

Command types:
  open_scene, select_node, set_property, play, stop, focus_node,
  reload_scene, run_script, screenshot, press_action, release_action,
  wait_frames, assert_node_property

Prosper v5.4
"""
from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

# Command type constants
CMD_OPEN_SCENE         = "open_scene"
CMD_SELECT_NODE        = "select_node"
CMD_SET_PROPERTY       = "set_property"
CMD_PLAY               = "play"
CMD_STOP               = "stop"
CMD_FOCUS_NODE         = "focus_node"
CMD_RELOAD_SCENE       = "reload_scene"
CMD_RUN_SCRIPT         = "run_script"
CMD_SCREENSHOT         = "screenshot"
CMD_PRESS_ACTION       = "press_action"
CMD_RELEASE_ACTION     = "release_action"
CMD_WAIT_FRAMES        = "wait_frames"
CMD_ASSERT_NODE_PROP   = "assert_node_property"


@dataclass
class GodotCommand:
    command_type: str
    params: Dict[str, Any] = field(default_factory=dict)
    session_id: str = ""
    timeout_seconds: float = 15.0


@dataclass
class CommandResult:
    success: bool
    session_id: str
    command_type: str
    response: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

    def to_dict(self) -> dict:
        return {
            "success":      self.success,
            "session_id":   self.session_id,
            "command_type": self.command_type,
            "response":     self.response or {},
            "error":        self.error,
        }


# Pending response futures: cmd_id -> asyncio.Future
_pending: Dict[str, asyncio.Future] = {}


def register_response(cmd_id: str, response: dict) -> None:
    """Called by the WebSocket handler when a command_result arrives from the plugin."""
    fut = _pending.pop(cmd_id, None)
    if fut and not fut.done():
        fut.set_result(response)


async def dispatch_command(
    session_id: str,
    command: GodotCommand,
    ws_sessions: Dict,
) -> CommandResult:
    """
    Send a command to the connected Godot editor session and await its response.

    ws_sessions is the _ws_sessions dict from routes/godot.py.
    """
    ws = ws_sessions.get(session_id)
    if not ws:
        return CommandResult(
            success=False,
            session_id=session_id,
            command_type=command.command_type,
            error=f"No active Godot session: '{session_id}'",
        )

    cmd_id = str(uuid.uuid4())
    payload = {
        "type":    "command",
        "command": command.command_type,
        "params":  command.params,
        "cmd_id":  cmd_id,
    }

    loop = asyncio.get_event_loop()
    fut: asyncio.Future = loop.create_future()
    _pending[cmd_id] = fut

    try:
        # Send with a timeout to avoid hanging if the websocket is stuck
        await asyncio.wait_for(ws.send_json(payload), timeout=5.0)
        response = await asyncio.wait_for(fut, timeout=command.timeout_seconds)
        return CommandResult(
            success=response.get("success", False),
            session_id=session_id,
            command_type=command.command_type,
            response=response.get("response"),
            error=response.get("error"),
        )
    except asyncio.TimeoutError:
        _pending.pop(cmd_id, None)
        # Determine if timeout happened on send or wait
        # We cannot distinguish easily, but we can assume it's the send if the future is not done?
        # For simplicity, we attribute to send timeout if it happens before waiting for future.
        # However, we have two separate waits. We'll catch the first timeout in the send and then the second.
        # Since we have two try blocks? Actually we have one try with two awaits.
        # If the first await times out, we jump to except and the future is not done.
        # If the second await times out, we also get TimeoutError but the send succeeded.
        # We'll just give a generic message.
        return CommandResult(
            success=False,
            session_id=session_id,
            command_type=command.command_type,
            error=f"Communication timed out: {command.command_type}",
        )
    except Exception as e:
        _pending.pop(cmd_id, None)
        return CommandResult(
            success=False,
            session_id=session_id,
            command_type=command.command_type,
            error=str(e),
        )


# ── Convenience helpers ───────────────────────────────────────────────────────

async def dispatch_open_scene(session_id: str, scene_path: str, ws_sessions: Dict) -> CommandResult:
    return await dispatch_command(session_id,
        GodotCommand(CMD_OPEN_SCENE, {"path": scene_path}, session_id), ws_sessions)


async def dispatch_play(session_id: str, ws_sessions: Dict) -> CommandResult:
    return await dispatch_command(session_id,
        GodotCommand(CMD_PLAY, {}, session_id), ws_sessions)


async def dispatch_stop(session_id: str, ws_sessions: Dict) -> CommandResult:
    return await dispatch_command(session_id,
        GodotCommand(CMD_STOP, {}, session_id), ws_sessions)


async def dispatch_select_node(session_id: str, node_path: str, ws_sessions: Dict) -> CommandResult:
    return await dispatch_command(session_id,
        GodotCommand(CMD_SELECT_NODE, {"path": node_path}, session_id), ws_sessions)


async def dispatch_set_property(
    session_id: str, node_path: str, property_name: str, value: Any, ws_sessions: Dict
) -> CommandResult:
    return await dispatch_command(session_id,
        GodotCommand(CMD_SET_PROPERTY,
                     {"path": node_path, "property": property_name, "value": value},
                     session_id),
        ws_sessions)


async def dispatch_screenshot(session_id: str, ws_sessions: Dict) -> CommandResult:
    return await dispatch_command(session_id,
        GodotCommand(CMD_SCREENSHOT, {}, session_id, timeout_seconds=20.0), ws_sessions)


def get_active_sessions(ws_sessions: Dict) -> List[str]:
    """Return list of currently connected Godot session IDs."""
    return list(ws_sessions.keys())
