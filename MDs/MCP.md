# Prosper v5.5 — MCP Integration Guide

## What's New

Prosper v5.5 adds full **Model Context Protocol (MCP)** support in both directions:

- **Prosper as MCP Client** — Prosper's LLM pipelines can call any external MCP server (filesystem, web fetch, GitHub, SQLite, Puppeteer) as native tools during inference
- **Prosper as MCP Server** — Claude Code, Claude Desktop, Cursor, and any other MCP client can call Prosper's game-building capabilities natively

---

## Quick Start

### 1. Install the MCP package

```bash
pip install mcp>=1.0
```

### 2. Connect Prosper as an MCP Server to Claude Code

Add to `~/.claude.json` (Claude Code) or `claude_desktop_config.json` (Claude Desktop):

```json
{
  "mcpServers": {
    "prosper": {
      "command": "python",
      "args": ["/path/to/prosper/mcp_server.py"],
      "env": {
        "PROSPER_BASE_URL": "http://localhost:8000",
        "PROSPER_SECRET": "your-secret-key"
      }
    }
  }
}
```

Claude Code will now see these tools:
- `mcp__prosper__think` — deep planning and reasoning
- `mcp__prosper__code` — code generation
- `mcp__prosper__build_game` — full game project generation
- `mcp__prosper__godot_command` — live Godot editor commands
- `mcp__prosper__roblox_economy` — revenue simulation
- `mcp__prosper__remember` — query Prosper's memory store
- `mcp__prosper__search_mechanic` — game mechanic research
- `mcp__prosper__autonomous_task` — long-running background tasks
- `mcp__prosper__mcp_tool_call` — proxy any MCP client tool
- `mcp__prosper__mcp_server_list` — list connected MCP servers
- `mcp__prosper__health` — check Prosper status

---

### 3. Connect External MCP Servers to Prosper (MCP Client)

Prosper can connect to any MCP server and inject its tools into every LLM call.

#### Via HTTP API

```bash
# Add a filesystem server (stdio transport)
curl -X POST http://localhost:8000/mcp/servers \
  -H "Content-Type: application/json" \
  -H "X-Prosper-Secret: your-secret" \
  -d '{
    "name": "filesystem",
    "transport": "stdio",
    "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", "/data"],
    "enabled": true
  }'

# Connect to it
curl -X POST http://localhost:8000/mcp/servers/filesystem/connect/sync \
  -H "X-Prosper-Secret: your-secret"

# Add a web fetch server
curl -X POST http://localhost:8000/mcp/servers \
  -H "Content-Type: application/json" \
  -H "X-Prosper-Secret: your-secret" \
  -d '{
    "name": "fetch",
    "transport": "stdio",
    "command": ["npx", "-y", "@modelcontextprotocol/server-fetch"],
    "enabled": true
  }'
```

#### Via config file (auto-connect on startup)

Edit `/data/prosper_mcp_servers.json` and set `"enabled": true` on any server:

```json
[
  {
    "name": "filesystem",
    "transport": "stdio",
    "command": ["npx", "-y", "@modelcontextprotocol/server-filesystem", "/data"],
    "enabled": true,
    "tags": ["filesystem", "builtin"]
  },
  {
    "name": "fetch",
    "transport": "stdio",
    "command": ["npx", "-y", "@modelcontextprotocol/server-fetch"],
    "enabled": true,
    "tags": ["web", "builtin"]
  }
]
```

Prosper connects to all `enabled: true` servers at startup.

---

## HTTP API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/mcp/servers` | List all configured servers + live status |
| `POST` | `/mcp/servers` | Add or update a server config |
| `DELETE` | `/mcp/servers/{name}` | Remove a server config |
| `POST` | `/mcp/servers/{name}/connect` | Connect (background) |
| `POST` | `/mcp/servers/{name}/connect/sync` | Connect (wait for tools) |
| `POST` | `/mcp/servers/{name}/disconnect` | Disconnect |
| `GET`  | `/mcp/tools` | All tools from all connected servers |
| `GET`  | `/mcp/tools/{server}` | Tools from one server |
| `POST` | `/mcp/call` | Invoke a tool directly |
| `GET`  | `/mcp/status` | Summary: connected count, total tools |
| `POST` | `/mcp/llm-with-tools` | Run the full LLM + tool loop |

---

## MCP Tool Pipeline Integrations

When MCP servers are connected, Prosper automatically upgrades its pipelines:

### Game Conductor (`/game/conductor/start`)
- **fetch server connected** → searches the web for real mechanic implementation patterns before scaffolding each system; research notes are injected into every system prompt
- **filesystem server connected** → writes all generated game files to `/data/builds/{slug}-{job_id}/` in addition to serving them as a ZIP

### Game Architect (`core/game_architect.py`)
- `research_mechanics_with_mcp(description, genre, platform)` — new async function that fetches real web references when the fetch server is connected, falls back to LLM synthesis otherwise

### LLM Core (`core/llm.py`)
- New `llm_call_with_tools()` function — drop-in replacement for `llm_call()` that automatically injects all connected MCP tools as function definitions and runs the multi-turn tool loop

### Tool Bridge (`core/mcp_tool_bridge.py`)
- `tool_call_loop(prompt, ...)` — full multi-turn agentic loop; up to 8 rounds (configurable via `PROSPER_MCP_MAX_ROUNDS`)
- `quick_tool_call(tool_name, args)` — one-shot tool invocation
- `fetch_url(url)` — convenience wrapper using the fetch MCP server (falls back to httpx)
- `read_file(path)` — convenience wrapper using the filesystem MCP server (falls back to disk)
- `write_file(path, content)` — write via filesystem MCP server (falls back to disk)
- `search_web(query)` — DuckDuckGo search via fetch MCP server

---

## Built-in MCP Server Defaults

Six servers come pre-configured (disabled by default, enable via API or config):

| Name | Transport | What it provides |
|------|-----------|-----------------|
| `filesystem` | stdio / npx | Read/write files in `/data` |
| `fetch` | stdio / npx | Fetch URLs and search the web |
| `memory` | stdio / npx | Key-value memory store |
| `github` | stdio / npx | GitHub repos, issues, PRs (needs `GITHUB_TOKEN`) |
| `sqlite` | stdio / npx | Query Prosper's own SQLite databases |
| `puppeteer` | stdio / npx | Browser automation and screenshots |

---

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `PROSPER_MCP_CONFIG` | `/data/prosper_mcp_servers.json` | Path to server config JSON |
| `PROSPER_MCP_MAX_ROUNDS` | `8` | Max tool-calling rounds per LLM call |
| `PROSPER_MCP_SERVER_TIMEOUT` | `300` | Timeout (s) for `mcp_server.py` → API calls |
| `PROSPER_BASE_URL` | `http://localhost:8000` | Prosper API URL used by `mcp_server.py` |

---

## Persistence Upgrades (v5.5)

Build jobs now survive restarts:

- **Game Conductor** (`/game/conductor/`) — jobs persisted to `conductor_jobs.db` SQLite; all jobs restored on startup
- **MMO Conductor** (`/game/mmo-conductor/`) — jobs persisted to `mmo_conductor_jobs.db` SQLite; all phases (PARSING → RUNNING → STITCHING → DONE) are checkpointed
