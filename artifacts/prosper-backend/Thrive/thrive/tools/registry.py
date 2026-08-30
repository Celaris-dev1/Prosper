"""Tool registry (design section 6, assessment 2.4/2.9).

Every capability — native or MCP-sourced — must register here with an
honest baseline tier or it is invisible to the loop and unenforced.
Unknown MCP tools default to quarantined+disabled (safer failure
direction); promotion to usable requires explicit review.
"""
from __future__ import annotations

import json

from ..ids import iso
from ..kernel.policy import (READ, ACT_REVERSIBLE, ACT_IRREVERSIBLE,
                              ACT_PHYSICAL)

TIER_ORDER = {READ: 0, ACT_REVERSIBLE: 1, ACT_IRREVERSIBLE: 2,
              ACT_PHYSICAL: 3}


class ToolRegistry:
    def __init__(self, store):
        self.store = store

    def register(self, name: str, description: str, tier: str,
                 domains: list | None = None, source: str = "native",
                 read_only: bool = False, enabled: bool = True,
                 quarantined: bool = False, mcp_server: str | None = None,
                 schema_version: str = "1",
                 param_policy: list | None = None) -> dict:
        if tier not in TIER_ORDER:
            raise ValueError(f"invalid tier {tier!r}")
        row = {
            "name": name, "description": description,
            "baseline_tier": tier, "domains_json": json.dumps(
                domains or ["general"]),
            "source": source, "mcp_server": mcp_server,
            "schema_version": schema_version, "enabled": 1 if enabled else 0,
            "quarantined": 1 if quarantined else 0,
            "read_only": 1 if read_only else 0,
            "param_policy_json": json.dumps(param_policy or []),
            "registered_at": iso(),
        }
        self.store.execute(
            "INSERT INTO tools (name, description, baseline_tier, "
            "domains_json, source, mcp_server, schema_version, enabled, "
            "quarantined, read_only, param_policy_json, registered_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(name) DO UPDATE SET description=excluded."
            "description, baseline_tier=excluded.baseline_tier, "
            "domains_json=excluded.domains_json, source=excluded.source, "
            "mcp_server=excluded.mcp_server, schema_version=excluded."
            "schema_version, enabled=excluded.enabled, quarantined="
            "excluded.quarantined, read_only=excluded.read_only, "
            "param_policy_json=excluded.param_policy_json",
            tuple(row.values()))
        return self.store.one("SELECT * FROM tools WHERE name=?", (name,))

    def get(self, name: str) -> dict | None:
        return self.store.one("SELECT * FROM tools WHERE name=?", (name,))

    def visible_to_planner(self) -> list[dict]:
        """Only enabled, non-quarantined tools are advertised."""
        return self.store.query(
            "SELECT name, description, baseline_tier, domains_json, "
            "source FROM tools WHERE enabled=1 AND quarantined=0 "
            "ORDER BY name")

    def list_all(self) -> list[dict]:
        rows = self.store.query("SELECT * FROM tools ORDER BY name")
        for r in rows:
            r["domains"] = json.loads(r.pop("domains_json") or "[]")
            r["param_policy"] = json.loads(
                r.pop("param_policy_json") or "[]")
        return rows

    def set_enabled(self, name: str, enabled: bool) -> None:
        self.store.execute("UPDATE tools SET enabled=? WHERE name=?",
                           (1 if enabled else 0, name))

    def set_quarantined(self, name: str, quarantined: bool) -> None:
        self.store.execute("UPDATE tools SET quarantined=? WHERE name=?",
                           (1 if quarantined else 0, name))

    # -- MCP boundary (assessment 2.9) ------------------------------------

    def register_mcp_server(self, server_name: str, tool_schemas: list[dict],
                            pinned_identity: str) -> dict:
        """Register every tool an MCP server exposes. All land quarantined;
        a schema change bumps version and re-quarantines the tool."""
        summary = {"server": server_name, "registered": [],
                   "requarantined": []}
        existing = {
            r["name"]: r
            for r in self.store.query("SELECT * FROM tools WHERE "
                                      "mcp_server=?", (server_name,))
        }
        for ts in tool_schemas:
            name = f"mcp.{server_name}.{ts['name']}"
            ver = str(ts.get("schema_version", "1"))
            prev = existing.get(name)
            requarantine = prev is not None and \
                prev["schema_version"] != ver
            self.register(
                name=name, description=str(ts.get("description", "")),
                tier=ts.get("baseline_tier", ACT_IRREVERSIBLE),
                domains=ts.get("domains"), source="mcp",
                read_only=bool(ts.get("read_only", False)),
                enabled=False, quarantined=True, mcp_server=server_name,
                schema_version=ver)
            summary["registered"].append(name)
            if requarantine:
                summary["requarantined"].append(name)
        self.store.audit("system", "mcp", "register_server",
                         detail={"server": server_name,
                                 "pinned_identity": pinned_identity,
                                 **summary})
        return summary
