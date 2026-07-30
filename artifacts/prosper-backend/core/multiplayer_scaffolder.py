"""
Multiplayer Scaffolder — Prosper 3.4
======================================
Generates a complete WebSocket multiplayer server alongside a game build.
Supports Phaser 3, Godot 4 (HTML5), Roblox, and generic browser targets.

Output per scaffold:
  server/index.js     — Node.js ws server (rooms, player join/leave, state sync)
  server/rooms.js     — Room class (players, state, broadcast)
  server/package.json — { ws, uuid }
  client_snippet      — Platform-specific client WebSocket integration code
  README_MULTIPLAYER.md — Local dev + deployment instructions

Sync strategies:
  server-authoritative — server owns game state, broadcasts deltas
  client-authoritative — clients own local state, relay to others
  lockstep             — turn-based synchronised step (strategy/card games)
"""
from __future__ import annotations

import json
from typing import Any, Dict, List

from core.llm import llm_call


# ── Result container ──────────────────────────────────────────────────────────

class MultiplayerResult:
    def __init__(
        self,
        server_index_js: str,
        server_rooms_js: str,
        package_json: str,
        client_snippet: str,
        readme: str,
    ):
        self.server_index_js = server_index_js
        self.server_rooms_js = server_rooms_js
        self.package_json    = package_json
        self.client_snippet  = client_snippet
        self.readme          = readme

    def to_dict(self) -> Dict[str, Any]:
        return {
            "server_index_js": self.server_index_js,
            "server_rooms_js": self.server_rooms_js,
            "package_json":    self.package_json,
            "client_snippet":  self.client_snippet,
            "readme":          self.readme,
        }

    def files(self) -> Dict[str, str]:
        """Return filename → content map for ZIP packaging."""
        return {
            "server/index.js":            self.server_index_js,
            "server/rooms.js":            self.server_rooms_js,
            "server/package.json":        self.package_json,
            "client_multiplayer_snippet": self.client_snippet,
            "README_MULTIPLAYER.md":      self.readme,
        }


# ── Scaffolder ────────────────────────────────────────────────────────────────

class MultiplayerScaffolder:
    """Generates WebSocket multiplayer server + client integration code."""

    _SYNC_DESCRIPTIONS = {
        "server-authoritative": (
            "The server is the single source of truth. Clients send input events "
            "(move, shoot, interact). The server validates and applies them, then "
            "broadcasts the new authoritative game state to all players in the room. "
            "Clients do client-side prediction and reconcile against server state."
        ),
        "client-authoritative": (
            "Each client owns its own player's state. Clients broadcast their "
            "local position/state to the server, which relays it to all other "
            "players. Simple and low-latency; best for non-competitive games."
        ),
        "lockstep": (
            "All clients simulate identically. Each tick, clients send their "
            "input for that tick. The server collects all inputs and broadcasts "
            "the combined input bundle. All clients advance the simulation "
            "together. Good for strategy or turn-based games."
        ),
    }

    _CLIENT_PLATFORM_HINTS = {
        "phaser+js": "Phaser 3 browser game (JavaScript). Use window.WebSocket. Integrate in the Preload or Boot scene.",
        "godot+gdscript": "Godot 4 HTML5 export. Use JavaScriptBridge.eval() to access window.WebSocket from GDScript.",
        "roblox+lua": "Roblox uses RemoteEvents internally; WebSocket is server-to-server only. Generate a Lua module that wraps HttpService to poll a REST relay instead.",
        "pygame": "Python pygame. Use the websockets library (asyncio) in a background thread.",
        "unity+csharp": "Unity C#. Use System.Net.WebSockets or NativeWebSocket package.",
    }

    async def generate(
        self,
        game_description: str,
        platform: str = "phaser+js",
        max_players: int = 4,
        room_mode: str = "public",
        sync_strategy: str = "server-authoritative",
        features: List[str] | None = None,
    ) -> MultiplayerResult:
        features = features or []
        sync_desc  = self._SYNC_DESCRIPTIONS.get(sync_strategy, self._SYNC_DESCRIPTIONS["server-authoritative"])
        client_hint = self._CLIENT_PLATFORM_HINTS.get(platform, "Browser WebSocket.")

        feature_notes = ""
        if "chat" in features:
            feature_notes += "\n- Include a chat message event (type: 'chat', payload: {from, text})."
        if "spectators" in features:
            feature_notes += "\n- Support spectator slots: players joining a full room become spectators (receive state but cannot send input)."
        if "reconnect" in features:
            feature_notes += "\n- Support reconnection: if a player disconnects, hold their slot for 30 s and restore state when they reconnect using their playerId."

        # ── 1. Generate server/index.js ──────────────────────────────────────
        server_prompt = f"""
You are an expert Node.js WebSocket server developer.

Game: {game_description}
Platform: {platform}
Max players per room: {max_players}
Room mode: {room_mode} (public = any player can join an open room; private = room owner shares a 6-char code; friend-code = same as private)
Sync strategy: {sync_strategy}
Sync description: {sync_desc}
{feature_notes}

Generate a complete, production-quality `server/index.js` file.
Requirements:
- Use the `ws` npm package (v8) for WebSocket, `uuid` for player IDs.
- Import rooms from `./rooms.js`.
- Handle events as JSON messages: {{ type, payload }}.
- Core events: join_room, leave_room, input (game input), ping/pong.
- Broadcast state updates to all players in the room at a fixed tick rate (20 Hz for server-authoritative, relay-on-receive for client-authoritative).
- On player disconnect: remove from room, broadcast player_left.
- Log connections and room events to console.
- Listen on PORT env var (default 3002).
- Include JSDoc comments on all major functions.
- Return ONLY the JavaScript code, no markdown fences.
""".strip()

        server_index = await llm_call(server_prompt, max_tokens=2200)
        server_index = _strip_fences(server_index)

        # ── 2. Generate server/rooms.js ──────────────────────────────────────
        rooms_prompt = f"""
Generate a `server/rooms.js` Node.js module for a {sync_strategy} multiplayer game.
Max players per room: {max_players}.
Room mode: {room_mode}.

The module must export a RoomManager class with:
  - createRoom(code?) → room object
  - joinRoom(code, playerSocket, playerId) → {{ room, role }} ('player' or 'spectator')
  - leaveRoom(playerId) → void
  - broadcast(roomCode, message, excludeId?) → void
  - getRoom(code) → room | null
  - listPublicRooms() → array of {{ code, playerCount, maxPlayers }}

A room object has: code (string), players (Map<id, socket>), state (object), createdAt.
For server-authoritative rooms: state holds the canonical game state dict.
Include JSDoc. Return ONLY the JavaScript code, no markdown.
""".strip()

        rooms_js = await llm_call(rooms_prompt, max_tokens=1400)
        rooms_js = _strip_fences(rooms_js)

        # ── 3. Generate client snippet ───────────────────────────────────────
        client_prompt = f"""
Generate a self-contained client-side multiplayer integration snippet for:
Platform: {client_hint}
Game: {game_description}
Sync strategy: {sync_strategy} ({sync_desc})
Server URL: ws://localhost:3002

The snippet must:
- Connect to the server WebSocket.
- Handle join_room / player_joined / player_left / state_update / game_input events.
- For {platform}: show how to wire this into the game loop / scene lifecycle.
- Include a sendInput(data) helper and an onStateUpdate(state) callback stub.
- Be copy-paste ready — no placeholders except SERVER_URL.
- Return ONLY the code (JS for browser/Phaser/Unity, GDScript for Godot, Lua for Roblox), no markdown fences.
""".strip()

        client_snippet = await llm_call(client_prompt, max_tokens=1200)
        client_snippet = _strip_fences(client_snippet)

        # ── 4. package.json ──────────────────────────────────────────────────
        package_json = json.dumps({
            "name": "prosper-multiplayer-server",
            "version": "1.0.0",
            "description": "WebSocket multiplayer server generated by Prosper 3.4",
            "main": "index.js",
            "scripts": {
                "start": "node index.js",
                "dev": "node --watch index.js"
            },
            "dependencies": {
                "ws": "^8.16.0",
                "uuid": "^9.0.0"
            },
            "engines": { "node": ">=18" }
        }, indent=2)

        # ── 5. README ────────────────────────────────────────────────────────
        readme = _build_readme(platform, sync_strategy, max_players, room_mode, features)

        return MultiplayerResult(
            server_index_js=server_index,
            server_rooms_js=rooms_js,
            package_json=package_json,
            client_snippet=client_snippet,
            readme=readme,
        )


# ── Helpers ───────────────────────────────────────────────────────────────────

def _strip_fences(text: str) -> str:
    """Remove ```js / ```javascript / ``` fences from LLM output."""
    lines = text.strip().splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def _build_readme(
    platform: str,
    sync_strategy: str,
    max_players: int,
    room_mode: str,
    features: List[str],
) -> str:
    feature_list = ", ".join(features) if features else "none"
    return f"""# Multiplayer Server — Prosper 3.4

Generated WebSocket server for **{platform}** games.

| Setting | Value |
|---|---|
| Sync strategy | `{sync_strategy}` |
| Max players / room | {max_players} |
| Room mode | `{room_mode}` |
| Extra features | {feature_list} |

## Quick Start (Local)

```bash
cd server
npm install
npm start
# Server listens on ws://localhost:3002
```

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `PORT` | `3002` | WebSocket server port |
| `MAX_ROOMS` | `100` | Maximum concurrent rooms |
| `TICK_RATE_HZ` | `20` | State broadcast frequency (server-authoritative only) |

## Message Protocol

All messages are JSON: `{{ "type": "...", "payload": {{...}} }}`

| Type (client→server) | Payload | Description |
|---|---|---|
| `join_room` | `{{ code?, playerId }}` | Join or create a room |
| `input` | `{{ ... }}` | Send game input |
| `ping` | `{{}}` | Keep-alive |

| Type (server→client) | Payload | Description |
|---|---|---|
| `joined` | `{{ roomCode, playerId, role }}` | Confirmed join |
| `player_joined` | `{{ playerId }}` | Another player arrived |
| `player_left` | `{{ playerId }}` | Player disconnected |
| `state_update` | `{{ state }}` | Authoritative game state |
| `pong` | `{{}}` | Keep-alive reply |

## Client Integration

Copy `client_multiplayer_snippet` into your game project and set `SERVER_URL`.
{"For Roblox, use the Lua relay module with HttpService instead of direct WebSocket." if platform == "roblox+lua" else ""}

## Deploying to Production

- **Railway / Render / Fly.io**: push the `server/` folder, set PORT env var.
- **Replit**: deploy the server folder as a separate Node.js repl.
- **Self-hosted**: `npm start` behind nginx with `proxy_pass` for WebSocket upgrade.
"""


# ═══════════════════════════════════════════════════════════════════════════════
# Prosper v5.4 — Anticheat Integration for All Platforms
# ═══════════════════════════════════════════════════════════════════════════════

from core.game_anticheat_generator import AntiCheatConfig, generate_anticheat as _generate_anticheat


def scaffold_with_anticheat(
    platform: str,
    result: "MultiplayerResult",
) -> dict:
    """
    Merge anticheat files into a MultiplayerResult.files() dict.

    Returns the full file set: server files + anticheat files.
    Used when the architect builds a multiplayer game — always include anticheat.
    """
    base_files = result.files()
    cfg = AntiCheatConfig(platform=platform)
    ac_files = _generate_anticheat(cfg)
    merged = {**base_files, **ac_files}

    # Prepend anticheat integration note to README
    ac_names = list(ac_files.keys())
    ac_note = (
        "\n\n## Anticheat (Prosper v5.4)\n\n"
        f"Anticheat files added for **{platform}**:\n"
        + "\n".join(f"- `{f}`" for f in ac_names)
        + "\n\nThe anticheat module is automatically loaded by the server.\n"
        "Configure `MAX_SPEED`, `RATE_LIMIT_RPS`, and `KICK_THRESHOLD` to match your game."
    )
    if "README_MULTIPLAYER.md" in merged:
        merged["README_MULTIPLAYER.md"] += ac_note

    return merged


def get_anticheat_summary(platform: str) -> dict:
    """Return a JSON-serializable summary of the generated anticheat config."""
    cfg = AntiCheatConfig(platform=platform)
    files = _generate_anticheat(cfg)
    return {
        "platform":                    platform,
        "anticheat_files":             list(files.keys()),
        "max_speed_units_per_second":  cfg.max_speed_units_per_second,
        "rate_limit_events_per_second": cfg.rate_limit_events_per_second,
        "rate_limit_burst":            cfg.rate_limit_burst,
        "detects": [
            "Speed hacks (position delta > MAX_SPEED)",
            "Fly hacks (Roblox: off-ground + upward velocity)",
            "Remote/message spam (token bucket rate limiter)",
            "Stat overflows (negative or astronomical values)",
            "Session kick on repeated violations",
        ],
    }
