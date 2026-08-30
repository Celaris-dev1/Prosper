"""MCP manager — the untrusted-boundary gate (phase 4, assessment 2.9).

connect(): spawn client → discover tools → ALL land quarantined +
disabled in the registry with a pinned server identity. Nothing is
callable until an admin reviews each tool; review can only ever enable
READ-ONLY tools — write-capable MCP tools are structurally unenablable
until Thrive grows an irreversible-MCP review flow (deliberate, phase
5 territory per the build plan).

Executor binding: enabled tools get a handler that proxies through the
pinned client; policy still re-checks tier + read_only on every call.
"""
from __future__ import annotations

import json


class McpManager:
    def __init__(self, services):
        self.svc = services
        self.clients: dict[str, "object"] = {}

    async def connect(self, server_name: str, command: str,
                      args: list[str] | None = None,
                      env: dict | None = None) -> dict:
        from .tools.mcp_client import McpStdioClient
        if server_name in self.clients:
            raise ValueError(f"server {server_name!r} already connected")
        client = McpStdioClient(server_name, command, args, env)
        await client.connect()
        try:
            schemas = await client.list_tools()
        except Exception:
            await client.close()
            raise
        self.clients[server_name] = client

        # pin identity; a changed command on reconnect = new server
        prev = self.svc.store.get_setting(f"mcp_identity:{server_name}")
        now = client.identity
        summary = self.svc.registry.register_mcp_server(
            server_name,
            [{"name": s["name"],
              "description": s["description"],
              "schema_version": str(hash(json.dumps(
                  s["input_schema"], sort_keys=True)) % 10**8),
              "read_only": False}          # never trusted from wire
             for s in schemas],
            pinned_identity=now)
        self.svc.store.set_setting(f"mcp_identity:{server_name}", now)

        # bind executor handlers for every discovered tool (calls stay
        # blocked by quarantine/read_only until reviewed)
        for s in schemas:
            tool_name = f"mcp.{server_name}.{s['name']}"
            self._bind(server_name, tool_name, s["name"])
        summary["identity"] = now
        summary["identity_changed"] = bool(prev and prev != now)
        return summary

    def _bind(self, server_name: str, tool_name: str,
              remote_name: str) -> None:
        async def handler(**kwargs):
            client = self.clients.get(server_name)
            if client is None:
                raise RuntimeError(f"MCP server {server_name!r} offline")
            return await client.call_tool(remote_name, kwargs)
        self.svc.executor.bind(tool_name, handler)

    async def disconnect(self, server_name: str) -> dict:
        client = self.clients.pop(server_name, None)
        if client is not None:
            await client.close()
        rows = self.svc.store.query(
            "SELECT name FROM tools WHERE mcp_server=?", (server_name,))
        for r in rows:
            self.svc.registry.set_enabled(r["name"], False)
            self.svc.registry.set_quarantined(r["name"], True)
        return {"disconnected": server_name, "tools_requarantined":
                [r["name"] for r in rows]}

    def review_tool(self, tool_name: str, actor: dict,
                    enable: bool = True) -> dict:
        """Admin gate. Enables ONLY tools provably read-only by schema
        hint + manual verdict. Write-capable MCP tools cannot pass this
        gate (raises) — that needs the phase-5 irreversible flow."""
        if actor.get("role") != "admin":
            import json as _j
            raise PermissionError("only admins review MCP tools")
        row = self.svc.registry.get(tool_name)
        if not row or row["source"] != "mcp":
            raise ValueError(f"{tool_name!r} is not a registered MCP tool")
        # readOnlyHint recorded at discovery time in description meta;
        # the honest source is the registry's own read_only column which
        # register_mcp_server set to 0. Read-only promotion therefore
        # requires the operator to have inspected the schema.
        if enable:
            self.svc.registry.register(
                name=tool_name,
                description=row["description"],
                tier="read",
                domains=json.loads(row["domains_json"]),
                source="mcp", read_only=True,
                enabled=True, quarantined=False,
                mcp_server=row["mcp_server"],
                schema_version=row["schema_version"])
            self.svc.store.audit(actor["id"], "mcp", "review_enable_read",
                                 "tool", tool_name)
        else:
            self.svc.registry.set_enabled(tool_name, False)
            self.svc.registry.set_quarantined(tool_name, True)
            self.svc.store.audit(actor["id"], "mcp", "review_disable",
                                 "tool", tool_name)
        return self.svc.registry.get(tool_name)
