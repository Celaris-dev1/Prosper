"""Read-only MCP client (phase 4, assessment 2.9).

Connects to external MCP servers over stdio using the official SDK —
same protocol as Hermes's client (forks/hermes-agent tools/mcp_tool.py)
and every standard server — but scoped to what Thrive's safety kernel
needs: discover tools, pin the server identity, call ONE tool.

Safety model (enforced elsewhere, restated here):
- Every discovered tool lands QUARANTINED + DISABLED in the registry
  regardless of what the server claims.
- Policy denies any source='mcp' tool whose read_only flag is not
  explicitly set by an admin review — write-capable MCP stays invisible
  to the planner.
- The pinned identity (sha256 of command+args) must match on reconnect;
  a changed server is treated as a NEW untrusted server.
"""
from __future__ import annotations

import hashlib
import json
from typing import Any


def pinned_identity(command: str, args: list[str]) -> str:
    return hashlib.sha256(
        json.dumps([command, list(args)]).encode()).hexdigest()[:32]


class McpStdioClient:
    """One long-lived connection to one MCP server process.

    The anyio transport + session are ENTERED and EXITED inside a single
    dedicated lifetime task (anyio cancel scopes are task-bound); other
    tasks talk to the session through plain method calls, which is safe.
    """

    def __init__(self, name: str, command: str, args: list[str] | None = None,
                 env: dict | None = None, timeout_s: float = 30.0):
        self.name = name
        self.command = command
        self.args = list(args or [])
        self.env = env or {}
        self.timeout_s = timeout_s
        self.identity = pinned_identity(command, self.args)
        self._session = None
        self._task = None

    async def __aenter__(self) -> "McpStdioClient":
        await self.connect()
        return self

    async def __aexit__(self, *exc) -> None:
        await self.close()

    async def connect(self) -> None:
        import asyncio
        self._connected = asyncio.Event()
        self._closing = asyncio.Event()
        self._connect_error: BaseException | None = None
        self._task = asyncio.create_task(
            self._lifetime(), name=f"mcp:{self.name}")
        await asyncio.wait_for(self._connected.wait(),
                               timeout=self.timeout_s)
        if self._connect_error is not None:
            raise self._connect_error

    async def _lifetime(self) -> None:
        """Owns the transport contexts for the whole connection life."""
        import asyncio
        import contextlib
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        params = StdioServerParameters(
            command=self.command, args=self.args,
            env={**self.env} if self.env else None)
        try:
            async with contextlib.AsyncExitStack() as stack:
                read, write = await stack.enter_async_context(
                    stdio_client(params))
                self._session = await stack.enter_async_context(
                    ClientSession(read, write))
                await self._session.initialize()
                self._connected.set()
                await self._closing.wait()
        except BaseException as e:                 # noqa: BLE036
            self._connect_error = e
        finally:
            self._session = None
            self._connected.set()                  # unblock connect()

    async def close(self) -> None:
        import asyncio
        if self._task is not None:
            self._closing.set()
            try:
                await asyncio.wait_for(asyncio.shield(self._task),
                                       timeout=5)
            except (asyncio.TimeoutError,
                    asyncio.CancelledError):
                self._task.cancel()
            self._task = None

    async def list_tools(self) -> list[dict]:
        """Normalized schemas: [{name, description, input_schema,
        read_only_hint}] — hints come from the server and are NOT
        trusted as authorization (registry still quarantines)."""
        import asyncio
        if self._session is None:
            raise RuntimeError("not connected")
        res = await asyncio.wait_for(self._session.list_tools(),
                                     timeout=self.timeout_s)
        out = []
        for t in getattr(res, "tools", []):
            out.append({
                "name": t.name,
                "description": getattr(t, "description", "") or "",
                "input_schema": getattr(t, "inputSchema", {}) or {},
                "read_only_hint": bool(getattr(
                    getattr(t, "annotations", None),
                    "readOnlyHint", False)),
            })
        return out

    async def call_tool(self, tool_name: str,
                        arguments: dict[str, Any]) -> dict:
        import asyncio
        if self._session is None:
            raise RuntimeError("not connected")
        res = await asyncio.wait_for(
            self._session.call_tool(tool_name,
                                    arguments=arguments or {}),
            timeout=self.timeout_s)
        texts = [getattr(c, "text", "") for c in
                 getattr(res, "content", []) or []]
        structured = getattr(res, "structuredContent", None)
        return {"is_error": bool(getattr(res, "isError", False)),
                "texts": [t for t in texts if t],
                "structured": structured}
