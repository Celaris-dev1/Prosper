"""
core/mcp_registry.py — MCP Client Registry
============================================
Prosper v5.5 — MCP Client (full native)

Manages live connections to external MCP servers. Each server is accessed via
its configured transport (stdio subprocess or SSE HTTP). Tools are namespaced
by server name so there are never collisions:

    filesystem__read_file
    fetch__fetch
    github__create_issue
    puppeteer__screenshot

Public API
----------
    await registry.connect(name)          — connect one server by name
    await registry.connect_all_enabled()  — connect all enabled servers at startup
    registry.all_tools()                  — [{"name": ..., "description": ..., "input_schema": ...}, ...]
    registry.tools_as_openai_functions()  — OpenAI-format [{"type":"function","function":{...}}, ...]
    await registry.call_tool(name, args)  — invoke a tool; returns result str
    registry.server_status()             — health summary for UI
    await registry.disconnect(name)       — cleanly disconnect one server
    await registry.disconnect_all()       — shutdown
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import sys
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger("prosper.mcp_registry")

try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.client.sse import sse_client
    from mcp.types import Tool
    _MCP_AVAILABLE = True
except ImportError:
    _MCP_AVAILABLE = False
    logger.warning("[MCP] mcp package not installed — MCP client disabled. Run: pip install mcp")


@dataclass
class _MCPConnection:
    name: str
    transport: str
    command: list[str]
    url: str
    env_extra: dict[str, str]
    tools: list[dict[str, Any]] = field(default_factory=list)
    connected: bool = False
    error: str = ""


class MCPRegistry:
    """Singleton registry of MCP server connections."""

    def __init__(self):
        self._conns: dict[str, _MCPConnection] = {}
        self._lock = asyncio.Lock()

    # ── Connection management ───────────────────────────────────────────────────

    async def connect(self, cfg: dict[str, Any]) -> bool:
        """Connect to one MCP server and discover its tools. Returns True on success."""
        if not _MCP_AVAILABLE:
            logger.error("[MCP] Cannot connect — mcp package not installed")
            return False

        name = cfg["name"]
        transport = cfg.get("transport", "stdio")

        conn = _MCPConnection(
            name=name,
            transport=transport,
            command=cfg.get("command", []),
            url=cfg.get("url", ""),
            env_extra=cfg.get("env", {}),
        )

        try:
            if transport == "stdio":
                tools = await self._discover_stdio(conn)
            elif transport == "sse":
                tools = await self._discover_sse(conn)
            else:
                raise ValueError(f"Unknown transport: {transport}")

            conn.tools = tools
            conn.connected = True
            conn.error = ""
            async with self._lock:
                self._conns[name] = conn
            logger.info(f"[MCP] Connected to '{name}' — {len(tools)} tools")
            return True

        except Exception as e:
            conn.connected = False
            conn.error = str(e)
            async with self._lock:
                self._conns[name] = conn
            logger.warning(f"[MCP] Failed to connect to '{name}': {e}")
            return False

    async def connect_all_enabled(self) -> dict[str, bool]:
        """Connect to all enabled servers from config. Returns {name: success}."""
        from core import mcp_config
        results: dict[str, bool] = {}
        for cfg in mcp_config.enabled_servers():
            results[cfg["name"]] = await self.connect(cfg)
        return results

    async def disconnect(self, name: str) -> None:
        async with self._lock:
            conn = self._conns.pop(name, None)
        if conn:
            conn.connected = False
            logger.info(f"[MCP] Disconnected '{name}'")

    async def disconnect_all(self) -> None:
        names = list(self._conns.keys())
        for name in names:
            await self.disconnect(name)

    # ── Tool discovery (short-lived session per call) ───────────────────────────

    async def _discover_stdio(self, conn: _MCPConnection) -> list[dict[str, Any]]:
        env = {**os.environ, **conn.env_extra}
        params = StdioServerParameters(command=conn.command[0], args=conn.command[1:], env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                return self._normalise_tools(conn.name, result.tools)

    async def _discover_sse(self, conn: _MCPConnection) -> list[dict[str, Any]]:
        async with sse_client(conn.url) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.list_tools()
                return self._normalise_tools(conn.name, result.tools)

    @staticmethod
    def _normalise_tools(server_name: str, raw_tools: list) -> list[dict[str, Any]]:
        out = []
        for t in raw_tools:
            schema = {}
            if hasattr(t, "inputSchema"):
                schema = t.inputSchema if isinstance(t.inputSchema, dict) else {}
            out.append({
                "name":         f"{server_name}__{t.name}",
                "description":  t.description or "",
                "input_schema": schema,
                "_server":      server_name,
                "_tool":        t.name,
            })
        return out

    # ── Tool invocation ─────────────────────────────────────────────────────────

    async def call_tool(self, namespaced_name: str, arguments: dict[str, Any]) -> str:
        """Invoke a tool by its namespaced name. Returns result as JSON string."""
        if not _MCP_AVAILABLE:
            return json.dumps({"error": "mcp package not installed"})

        # Find the connection
        server_name = None
        tool_name_raw = None
        for name, conn in self._conns.items():
            if namespaced_name.startswith(f"{name}__"):
                server_name = name
                tool_name_raw = namespaced_name[len(f"{name}__"):]
                break

        if not server_name:
            return json.dumps({"error": f"No connected server for tool '{namespaced_name}'"})

        conn = self._conns[server_name]

        try:
            if conn.transport == "stdio":
                return await self._invoke_stdio(conn, tool_name_raw, arguments)
            else:
                return await self._invoke_sse(conn, tool_name_raw, arguments)
        except Exception as e:
            logger.error(f"[MCP] Tool call failed — {namespaced_name}: {e}")
            return json.dumps({"error": str(e)})

    async def _invoke_stdio(self, conn: _MCPConnection, tool: str, args: dict) -> str:
        env = {**os.environ, **conn.env_extra}
        params = StdioServerParameters(command=conn.command[0], args=conn.command[1:], env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool, args)
                parts = []
                for c in result.content:
                    if hasattr(c, "text"):
                        parts.append(c.text)
                    elif hasattr(c, "data"):
                        parts.append(f"<binary:{len(c.data)}bytes>")
                return "\n".join(parts) if parts else json.dumps({"ok": True})

    async def _invoke_sse(self, conn: _MCPConnection, tool: str, args: dict) -> str:
        async with sse_client(conn.url) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool, args)
                parts = [c.text for c in result.content if hasattr(c, "text")]
                return "\n".join(parts) if parts else json.dumps({"ok": True})

    # ── Tool catalog (for LLM injection) ───────────────────────────────────────

    def all_tools(self) -> list[dict[str, Any]]:
        """All tools from all connected servers."""
        out = []
        for conn in self._conns.values():
            if conn.connected:
                out.extend(conn.tools)
        return out

    def tools_as_openai_functions(self) -> list[dict[str, Any]]:
        """OpenAI function-calling format: [{"type":"function","function":{...}}]"""
        funcs = []
        for t in self.all_tools():
            schema = t.get("input_schema", {})
            if not isinstance(schema, dict):
                schema = {}
            funcs.append({
                "type": "function",
                "function": {
                    "name":        t["name"],
                    "description": t["description"],
                    "parameters":  schema if schema else {"type": "object", "properties": {}},
                }
            })
        return funcs

    def tools_for_server(self, server_name: str) -> list[dict[str, Any]]:
        conn = self._conns.get(server_name)
        return conn.tools if conn and conn.connected else []

    def get_tool(self, namespaced_name: str) -> dict[str, Any] | None:
        for conn in self._conns.values():
            for t in conn.tools:
                if t["name"] == namespaced_name:
                    return t
        return None

    # ── Status ──────────────────────────────────────────────────────────────────

    def server_status(self) -> list[dict[str, Any]]:
        return [
            {
                "name":       name,
                "transport":  conn.transport,
                "connected":  conn.connected,
                "tool_count": len(conn.tools),
                "error":      conn.error,
            }
            for name, conn in self._conns.items()
        ]

    def is_connected(self, name: str) -> bool:
        conn = self._conns.get(name)
        return bool(conn and conn.connected)

    def connected_count(self) -> int:
        return sum(1 for c in self._conns.values() if c.connected)


# ── Global singleton ────────────────────────────────────────────────────────────
_registry: MCPRegistry | None = None


def get_registry() -> MCPRegistry:
    global _registry
    if _registry is None:
        _registry = MCPRegistry()
    return _registry


async def startup_connect() -> dict[str, bool]:
    """Called during FastAPI lifespan startup."""
    reg = get_registry()
    results = await reg.connect_all_enabled()
    if results:
        ok = [n for n, s in results.items() if s]
        fail = [n for n, s in results.items() if not s]
        logger.info(f"[MCP] Startup: connected={ok} failed={fail}")
    else:
        logger.info("[MCP] No enabled MCP servers configured")
    return results
