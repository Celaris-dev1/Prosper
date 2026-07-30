"""
Game Decomposer — Prosper 3.4
================================
Takes a high-level game spec and decomposes it into an ordered, dependency-resolved
list of build systems. Each system is a self-contained scaffold task that the
Game Conductor executes in topological order.

Supports any platform/genre. For multiplayer games, automatically includes
auth, world-server, persistence, and client-integration systems.

Output:
  List[SystemSpec] — ordered so dependencies always precede dependents.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from core.llm import llm_call


# ── Data models ───────────────────────────────────────────────────────────────

@dataclass
class SystemSpec:
    id: str                          # snake_case identifier e.g. "combat_system"
    name: str                        # human label e.g. "Combat System"
    description: str                 # what to build + key requirements
    depends_on: List[str]            # ids of systems this one imports from
    output_files: List[str]          # expected file paths this system produces
    platform_layer: str              # "backend" | "client" | "shared"
    priority: int                    # lower = builds first

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class DecomposedGame:
    title: str
    genre: str
    platform: str
    multiplayer: bool
    systems: List[SystemSpec]        # topologically sorted

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "genre": self.genre,
            "platform": self.platform,
            "multiplayer": self.multiplayer,
            "systems": [s.to_dict() for s in self.systems],
        }


# ── Decomposer ────────────────────────────────────────────────────────────────

class GameDecomposer:
    """
    Decomposes a game description into ordered build systems.
    Uses a single LLM call to produce the full dependency graph.
    Falls back to a sensible genre-appropriate default if the LLM output is unparseable.
    """

    async def decompose(
        self,
        title: str,
        description: str,
        platform: str,
        genre: str,
        multiplayer: bool = False,
        max_players: int = 4,
        extra_systems: List[str] | None = None,
    ) -> DecomposedGame:
        prompt = self._build_prompt(
            title, description, platform, genre,
            multiplayer, max_players, extra_systems or [],
        )
        raw = await llm_call(prompt, max_tokens=2400)
        systems = self._parse(raw)

        if not systems:
            systems = self._fallback(platform, genre, multiplayer)

        # Topological sort
        systems = _topo_sort(systems)

        return DecomposedGame(
            title=title,
            genre=genre,
            platform=platform,
            multiplayer=multiplayer,
            systems=systems,
        )

    # ── Internal ──────────────────────────────────────────────────────────────

    def _build_prompt(
        self,
        title: str,
        description: str,
        platform: str,
        genre: str,
        multiplayer: bool,
        max_players: int,
        extra_systems: List[str],
    ) -> str:
        multi_note = (
            f"\nThis is a MULTIPLAYER game (up to {max_players} players). "
            "You MUST include backend systems: auth_server, world_server, persistence_layer. "
            "The world_server uses WebSocket (Node.js ws library). "
            "persistence_layer uses SQLite (better-sqlite3) for easy self-hosting, Postgres-compatible schema."
            if multiplayer else ""
        )
        extra_note = (
            f"\nAdditional systems requested by user: {', '.join(extra_systems)}."
            if extra_systems else ""
        )

        return f"""
You are an expert game architect. Decompose the following game into a list of self-contained build systems.

Game Title: {title}
Genre: {genre}
Platform: {platform}
Description: {description}
{multi_note}
{extra_note}

Rules:
1. Each system is ONE coherent unit of functionality (e.g. "Combat System", "Inventory System").
2. List 6–12 systems maximum. Do not split too fine.
3. Each system must have an `id` (snake_case), `name`, `description` (2-3 sentences of what to build),
   `depends_on` (list of ids it imports from), `output_files` (list of file paths it produces),
   `platform_layer` ("backend" | "client" | "shared"), and `priority` (int, lower = earlier).
4. Each system MUST produce at least 5 files: index.js (main logic), constants.js (all numerical values), handlers.js (event/message handlers), schema.js (data structures), tests/[system].test.js (basic test coverage).
4. Dependencies must always have a lower priority number than the systems that depend on them.
5. A final system with id "integration_pass" must always be last — it wires all systems together.
6. For multiplayer: auth_server (priority 1), world_server (priority 2), persistence_layer (priority 2)
   must be backend systems with no cross-dependencies between them.
7. Production-quality: each system description should specify error handling, reconnection,
   input validation, and any relevant security concerns.

Return a JSON array of system objects. No markdown, no prose — just the JSON array.

Example entry:
{{
  "id": "combat_system",
  "name": "Combat System",
  "description": "Implements weapon firing, projectile physics, hit detection, shield/health management, and kill events. Includes server-side hit validation for multiplayer anti-cheat. Handles edge cases: simultaneous kills, respawn immunity window, out-of-bounds projectiles.",
  "depends_on": ["player_controller", "world_server"],
  "output_files": ["client/src/systems/combat/index.js", "client/src/systems/combat/constants.js", "client/src/systems/combat/handlers.js", "client/src/systems/combat/schema.js", "tests/combat.test.js"],
  "platform_layer": "shared",
  "priority": 3
}}
""".strip()

    def _parse(self, raw: str) -> List[SystemSpec]:
        # Strip markdown fences if present
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.splitlines()
            raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        # Find JSON array
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return []

        try:
            data = json.loads(match.group())
        except json.JSONDecodeError:
            return []

        systems = []
        for item in data:
            try:
                systems.append(SystemSpec(
                    id=item["id"],
                    name=item["name"],
                    description=item["description"],
                    depends_on=item.get("depends_on", []),
                    output_files=item.get("output_files", []),
                    platform_layer=item.get("platform_layer", "shared"),
                    priority=item.get("priority", 99),
                ))
            except (KeyError, TypeError):
                continue

        return systems

    def _fallback(self, platform: str, genre: str, multiplayer: bool) -> List[SystemSpec]:
        """Genre-appropriate default system list if LLM output fails."""
        systems: List[SystemSpec] = []

        if multiplayer:
            systems += [
                SystemSpec("auth_server",       "Auth Server",        "JWT register/login/refresh. Password hashing with bcrypt. Rate-limited endpoints. Token blacklist for logout.", [], ["server/auth.js", "server/auth_middleware.js"],  "backend", 1),
                SystemSpec("persistence_layer",  "Persistence Layer",  "SQLite schema (better-sqlite3). Tables: players, sessions, inventory, world_state. CRUD helpers. Postgres-compatible DDL. WAL mode for concurrent reads.", [], ["server/db.js", "server/schema.sql"], "backend", 1),
                SystemSpec("world_server",       "World Server",       "Node.js ws WebSocket server. Room/zone management, interest management (only broadcast nearby entities). 20 Hz tick loop. Reconnection with 30s slot hold. Rate limiting per connection.", ["auth_server", "persistence_layer"], ["server/world.js", "server/rooms.js", "server/package.json"], "backend", 2),
            ]

        p_map: Dict[str, str] = {
            "phaser+js": "Phaser 3 (JavaScript)",
            "godot+gdscript": "Godot 4 (GDScript)",
            "roblox+lua": "Roblox (Lua)",
            "pygame": "Pygame (Python)",
        }
        p_label = p_map.get(platform, platform)

        if genre in ("shooter", "rpg", "survival", "racing", "fighting"):
            systems += [
                SystemSpec("player_controller", "Player Controller",  f"{p_label} player movement, input handling, animation state machine, camera follow. Smooth lerp, edge-case handling for diagonal movement and wall clipping.", ["world_server"] if multiplayer else [], [f"client/src/player.{_ext(platform)}"], "client", 3),
                SystemSpec("combat_system",     "Combat System",       "Weapon firing, projectile physics, hit detection, shield/health. Server-side validation for multiplayer. Respawn immunity, simultaneous-kill resolution.", ["player_controller"] + (["world_server"] if multiplayer else []), [f"client/src/combat.{_ext(platform)}"] + (["server/combat.js"] if multiplayer else []), "shared" if multiplayer else "client", 4),
                SystemSpec("enemy_ai",          "Enemy AI",            "Patrol, aggro radius, pathfinding (A* or navmesh), attack patterns, difficulty scaling. Pooled enemies for performance. Boss variants.", ["player_controller", "combat_system"], [f"client/src/enemy.{_ext(platform)}"], "client", 5),
            ]
        elif genre in ("tycoon", "idle", "simulator"):
            systems += [
                SystemSpec("economy_engine",   "Economy Engine",      "Producers, consumers, currency, upgrade tree. Tick-based income calculation. Prestige/reset system. Offline earnings catch-up.", [], [f"client/src/economy.{_ext(platform)}"], "client", 3),
                SystemSpec("ui_system",        "UI System",           "HUD, shop panel, upgrade buttons, income display, notification toasts. Responsive layout for different screen sizes.", ["economy_engine"], [f"client/src/ui.{_ext(platform)}"], "client", 4),
            ]
        else:
            systems += [
                SystemSpec("core_gameplay",    "Core Gameplay",       f"Primary game loop, player input, main mechanic implementation for {genre}. Win/lose conditions, scoring.", [], [f"client/src/gameplay.{_ext(platform)}"], "client", 3),
                SystemSpec("ui_system",        "UI System",           "HUD, menus, score display, game-over screen. Clean separation from game logic.", ["core_gameplay"], [f"client/src/ui.{_ext(platform)}"], "client", 4),
            ]

        if multiplayer:
            systems.append(SystemSpec("client_network", "Client Network Layer", "WebSocket client wrapper. Auto-reconnect with exponential backoff (max 5 retries). Message queue during disconnect. Latency display. Server message handlers for all game events.", ["world_server", "player_controller"], [f"client/src/network/{_ext(platform)}/index.{_ext(platform)}", f"client/src/network/{_ext(platform)}/constants.{_ext(platform)}", f"client/src/network/{_ext(platform)}/handlers.{_ext(platform)}", f"client/src/network/{_ext(platform)}/schema.{_ext(platform)}", f"tests/network.test.{_ext(platform)}"], "client", 4))

        systems.append(SystemSpec("integration_pass", "Integration Pass", "Wire all systems together. Ensure all imports resolve. Add entry point (index.js / main scene). Write README with setup instructions, env vars, and deploy guide.", [s.id for s in systems], ["README.md", "docker-compose.yml", "package.json"] + (["server/index.js", "server/constants.js"] if multiplayer else [f"client/src/index.{_ext(platform)}", f"client/src/constants.{_ext(platform)}"]), "shared", 99))

        return systems


# ── Topological sort ──────────────────────────────────────────────────────────

def _topo_sort(systems: List[SystemSpec]) -> List[SystemSpec]:
    """Kahn's algorithm — stable sort preserving priority within same depth."""
    by_id = {s.id: s for s in systems}
    in_degree = {s.id: 0 for s in systems}
    dependents: Dict[str, List[str]] = {s.id: [] for s in systems}

    for s in systems:
        for dep in s.depends_on:
            if dep in by_id:
                in_degree[s.id] += 1
                dependents[dep].append(s.id)

    # Start with nodes that have no dependencies, sorted by priority
    queue = sorted(
        [s for s in systems if in_degree[s.id] == 0],
        key=lambda s: s.priority,
    )
    result = []

    while queue:
        node = queue.pop(0)
        result.append(node)
        newly_free = []
        for dep_id in dependents[node.id]:
            in_degree[dep_id] -= 1
            if in_degree[dep_id] == 0:
                newly_free.append(by_id[dep_id])
        newly_free.sort(key=lambda s: s.priority)
        queue = sorted(queue + newly_free, key=lambda s: s.priority)

    # Append any remaining (cycle protection)
    seen = {s.id for s in result}
    for s in systems:
        if s.id not in seen:
            result.append(s)

    return result


def _ext(platform: str) -> str:
    return {"phaser+js": "js", "godot+gdscript": "gd", "roblox+lua": "lua", "pygame": "py", "unity+csharp": "cs"}.get(platform, "js")
