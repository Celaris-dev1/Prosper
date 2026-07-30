"""
routes/mcp.py — MCP Client Management API
==========================================
Prosper v5.5 — MCP Client (full native)

HTTP endpoints for managing MCP server connections, browsing tools,
and invoking tools directly from the Prosper UI or other services.

Endpoints
---------
  GET    /mcp/servers              — list all configured servers + connection status
  POST   /mcp/servers              — add or update a server config
  DELETE /mcp/servers/{name}       — remove a server config
  POST   /mcp/servers/{name}/connect    — connect to a server (also re-connects)
  POST   /mcp/servers/{name}/disconnect — disconnect from a server
  GET    /mcp/tools                — list all tools from all connected servers
  GET    /mcp/tools/{server_name}  — tools from one specific server
  POST   /mcp/call                 — invoke a tool by name
  GET    /mcp/status               — summary: connected count, total tools
"""
from __future__ import annotations

import json
import logging
from typing import Any, Optional

from fastapi import APIRouter, BackgroundTasks, HTTPException, status
from pydantic import BaseModel

from core.mcp_registry import get_registry
from core import mcp_config

logger = logging.getLogger("prosper.routes.mcp")

router = APIRouter(prefix="/mcp", tags=["MCP Client"])


# ── Request / response models ───────────────────────────────────────────────────

class ServerConfig(BaseModel):
    name:      str
    transport: str = "stdio"
    command:   list[str] = []
    url:       str = ""
    env:       dict[str, str] = {}
    enabled:   bool = False
    tags:      list[str] = []


class ToolCallRequest(BaseModel):
    tool_name: str
    arguments: dict[str, Any] = {}


# ── Endpoints ──────────────────────────────────────────────────────────────────

@router.get("/servers")
async def list_servers():
    """All configured servers with live connection status."""
    configs = mcp_config.load()
    registry = get_registry()
    status_map = {s["name"]: s for s in registry.server_status()}

    result = []
    for cfg in configs:
        name = cfg["name"]
        live = status_map.get(name, {})
        result.append({
            **cfg,
            "connected":  live.get("connected", False),
            "tool_count": live.get("tool_count", 0),
            "error":      live.get("error", ""),
        })
    return {"servers": result, "connected_count": registry.connected_count()}


@router.post("/servers", status_code=status.HTTP_201_CREATED)
async def upsert_server(cfg: ServerConfig):
    """Add or update a server configuration."""
    mcp_config.upsert(cfg.model_dump())
    return {"ok": True, "name": cfg.name}


@router.delete("/servers/{name}")
async def delete_server(name: str):
    """Remove a server configuration (also disconnects it)."""
    registry = get_registry()
    if registry.is_connected(name):
        await registry.disconnect(name)
    removed = mcp_config.remove(name)
    if not removed:
        raise HTTPException(status_code=404, detail=f"Server '{name}' not found")
    return {"ok": True, "name": name}


@router.post("/servers/{name}/connect")
async def connect_server(name: str, background_tasks: BackgroundTasks):
    """Connect (or reconnect) to a configured MCP server."""
    cfg = mcp_config.get(name)
    if not cfg:
        raise HTTPException(status_code=404, detail=f"Server '{name}' not configured")

    registry = get_registry()

    async def _do_connect():
        ok = await registry.connect(cfg)
        logger.info(f"[MCP] Connect '{name}': {'ok' if ok else 'failed'}")

    background_tasks.add_task(_do_connect)
    return {"ok": True, "name": name, "message": "Connecting in background"}


@router.post("/servers/{name}/connect/sync")
async def connect_server_sync(name: str):
    """Connect (or reconnect) synchronously. Waits for tool discovery to complete."""
    cfg = mcp_config.get(name)
    if not cfg:
        raise HTTPException(status_code=404, detail=f"Server '{name}' not configured")

    registry = get_registry()
    ok = await registry.connect(cfg)
    if not ok:
        status_info = next((s for s in registry.server_status() if s["name"] == name), {})
        raise HTTPException(
            status_code=503,
            detail=f"Failed to connect to '{name}': {status_info.get('error', 'unknown error')}",
        )
    tools = registry.tools_for_server(name)
    return {"ok": True, "name": name, "tool_count": len(tools), "tools": [t["name"] for t in tools]}


@router.post("/servers/{name}/disconnect")
async def disconnect_server(name: str):
    """Disconnect from an MCP server."""
    registry = get_registry()
    await registry.disconnect(name)
    return {"ok": True, "name": name}


@router.get("/tools")
async def list_tools(server: Optional[str] = None):
    """List all tools from connected servers (or filter by server name)."""
    registry = get_registry()
    if server:
        tools = registry.tools_for_server(server)
    else:
        tools = registry.all_tools()
    return {
        "tools": [
            {
                "name":        t["name"],
                "description": t["description"],
                "server":      t.get("_server", ""),
                "tool":        t.get("_tool",   ""),
                "schema":      t.get("input_schema", {}),
            }
            for t in tools
        ],
        "count": len(tools),
    }


@router.get("/tools/{server_name}")
async def list_server_tools(server_name: str):
    """List tools from one specific server."""
    registry = get_registry()
    if not registry.is_connected(server_name):
        raise HTTPException(status_code=404, detail=f"Server '{server_name}' not connected")
    tools = registry.tools_for_server(server_name)
    return {"server": server_name, "tools": tools, "count": len(tools)}


@router.post("/call")
async def call_tool(req: ToolCallRequest):
    """Invoke an MCP tool directly. Tool name must be namespaced (server__tool)."""
    registry = get_registry()

    if not registry.get_tool(req.tool_name):
        # Check if we know which server it belongs to
        server_name = req.tool_name.split("__")[0] if "__" in req.tool_name else None
        if server_name and not registry.is_connected(server_name):
            raise HTTPException(
                status_code=503,
                detail=f"Server '{server_name}' not connected. POST /mcp/servers/{server_name}/connect first.",
            )
        raise HTTPException(status_code=404, detail=f"Tool '{req.tool_name}' not found")

    result = await registry.call_tool(req.tool_name, req.arguments)
    return {"tool": req.tool_name, "result": result}


@router.get("/status")
async def mcp_status():
    """Overall MCP client health summary."""
    registry = get_registry()
    servers  = registry.server_status()
    tools    = registry.all_tools()
    return {
        "connected_servers": registry.connected_count(),
        "total_servers":     len(mcp_config.load()),
        "total_tools":       len(tools),
        "servers":           servers,
        "tool_names":        [t["name"] for t in tools],
    }


@router.post("/llm-with-tools")
async def llm_with_tools(body: dict):
    """
    Run the full tool-calling LLM loop — inject all connected MCP tools,
    let the model call them, and return the final response.

    Body: { prompt, system?, mode?, temperature?, max_tokens? }
    """
    from core.mcp_tool_bridge import tool_call_loop

    prompt = body.get("prompt", "")
    if not prompt:
        raise HTTPException(status_code=400, detail="'prompt' is required")

    result = await tool_call_loop(
        prompt       = prompt,
        system       = body.get("system"),
        mode         = body.get("mode", "default"),
        temperature  = body.get("temperature"),
        max_tokens   = body.get("max_tokens"),
    )
    return {"response": result}
