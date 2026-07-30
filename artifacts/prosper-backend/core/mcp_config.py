"""
core/mcp_config.py — MCP Server Configuration Store
======================================================
Loads, saves, and validates configurations for external MCP servers that
Prosper connects to as a client. Config is persisted to JSON on disk so it
survives restarts; defaults are also readable from the environment.

Schema for each server entry:
  {
    "name":      str   — unique identifier / tool namespace prefix
    "transport": str   — "stdio" | "sse"
    "command":   list  — argv for stdio transport  (e.g. ["npx", "@modelcontextprotocol/server-filesystem", "/data"])
    "url":       str   — SSE endpoint URL          (e.g. "http://localhost:9000/sse")
    "env":       dict  — extra env vars passed to the subprocess (stdio only)
    "enabled":   bool  — whether to auto-connect on startup
    "tags":      list  — e.g. ["filesystem","builtin"] for UI filtering
  }
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

_CONFIG_PATH = Path(
    os.getenv("PROSPER_MCP_CONFIG", "/data/prosper_mcp_servers.json")
)

_BUILTIN_DEFAULTS: list[dict[str, Any]] = [
    {
        "name":      "filesystem",
        "transport": "stdio",
        "command":   ["npx", "-y", "@modelcontextprotocol/server-filesystem", "/data"],
        "env":       {},
        "enabled":   False,
        "tags":      ["filesystem", "builtin"],
    },
    {
        "name":      "fetch",
        "transport": "stdio",
        "command":   ["npx", "-y", "@modelcontextprotocol/server-fetch"],
        "env":       {},
        "enabled":   False,
        "tags":      ["web", "builtin"],
    },
    {
        "name":      "memory",
        "transport": "stdio",
        "command":   ["npx", "-y", "@modelcontextprotocol/server-memory"],
        "env":       {},
        "enabled":   False,
        "tags":      ["memory", "builtin"],
    },
    {
        "name":      "github",
        "transport": "stdio",
        "command":   ["npx", "-y", "@modelcontextprotocol/server-github"],
        "env":       {"GITHUB_PERSONAL_ACCESS_TOKEN": os.getenv("GITHUB_TOKEN", "")},
        "enabled":   False,
        "tags":      ["vcs", "builtin"],
    },
    {
        "name":      "sqlite",
        "transport": "stdio",
        "command":   ["npx", "-y", "@modelcontextprotocol/server-sqlite", "--db-path", "/data/prosper.db"],
        "env":       {},
        "enabled":   False,
        "tags":      ["database", "builtin"],
    },
    {
        "name":      "puppeteer",
        "transport": "stdio",
        "command":   ["npx", "-y", "@modelcontextprotocol/server-puppeteer"],
        "env":       {},
        "enabled":   False,
        "tags":      ["browser", "builtin"],
    },
]


def load() -> list[dict[str, Any]]:
    """Load server list from disk; seed with builtins if file is absent."""
    if not _CONFIG_PATH.exists():
        _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        _CONFIG_PATH.write_text(json.dumps(_BUILTIN_DEFAULTS, indent=2))
        return list(_BUILTIN_DEFAULTS)
    try:
        return json.loads(_CONFIG_PATH.read_text())
    except Exception as e:
        print(f"[MCP-Config] Failed to parse config: {e} — resetting to defaults")
        return list(_BUILTIN_DEFAULTS)


def save(servers: list[dict[str, Any]]) -> None:
    """Persist the full server list to disk."""
    _CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    _CONFIG_PATH.write_text(json.dumps(servers, indent=2))


def get(name: str) -> dict[str, Any] | None:
    for s in load():
        if s["name"] == name:
            return s
    return None


def upsert(server: dict[str, Any]) -> None:
    servers = load()
    for i, s in enumerate(servers):
        if s["name"] == server["name"]:
            servers[i] = server
            save(servers)
            return
    servers.append(server)
    save(servers)


def remove(name: str) -> bool:
    servers = load()
    before = len(servers)
    servers = [s for s in servers if s["name"] != name]
    if len(servers) < before:
        save(servers)
        return True
    return False


def enabled_servers() -> list[dict[str, Any]]:
    return [s for s in load() if s.get("enabled", False)]
