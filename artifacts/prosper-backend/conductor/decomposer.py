"""
Decomposer — Prosper 3.0  (Security-First DAG Planning)
========================================================
Turn a product spec into a DAG of buildable units.

Phase 4 upgrades:
  - Mandatory `security-contracts` unit injected into every plan
    (authentication, authorisation, rate limiting, input validation)
  - Security-first prompt: every unit must document its threat model
  - Cross-unit contract enforcement: contracts unit produces a
    `security.schema.json` consumed by all service units
  - Corrective retry loop with schema validation

Game Decomposer (CC0 merge):
  - GameDecomposer class for genre-aware game system DAGs
  - Accepts game description + platform + genre + multiplayer flag
  - Returns list[GameSystemUnit] in topological order
  - Uses game_genre_profile.py for 17-genre fallback system lists
  - Injects DesignSubagent as system 0 (runs before any code system)
  - Injects multiplayer_scaffold system when multiplayer=True
  - Injects balance_validator system for genres with combat formulas
  - Injects economy_simulator system for genres with economy rules
  - Falls back to 17-genre default system list if LLM decomposition fails
  - Distinguishes single-service games (tier 0-2) vs multi-service games (tier 3+)
    via platform_layer field ("backend" | "client" | "shared")
"""
from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from .models import ProjectPlan, ProjectSpec, Unit, UnitKind, GameSystemUnit
from .orchestrator_client import OrchestratorClient


_PROMPT = """You are the planner inside the Prosper Conductor. You build SECURE, production-grade software.

Decompose the product spec below into a dependency graph of small, buildable units.
Each unit must fit inside a single Prosper run:
  - at most ~8 endpoints, OR
  - at most one frontend area (e.g. "auth pages" or "dashboard"), OR
  - at most one DB schema, OR
  - at most one integration with one external service.

SECURITY-FIRST HARD RULES (non-negotiable):
  0. The FIRST unit MUST be of kind 'contracts' and MUST include:
       - OpenAPI spec (all endpoints)
       - JSON schemas (all request/response bodies)
       - SQL DDL (all tables)
       - security.schema.json (auth model: JWT/session, rate limits, RBAC roles)
     This is the source of truth every other unit must consume.
  1. The SECOND unit (or early unit) MUST be of kind 'service' with id ending in
     '-security' or 'auth-service', covering: JWT/session auth, RBAC middleware,
     rate limiting, CORS config, input sanitisation middleware.
  2. Every service unit MUST consume 'security.schema.json' from the contracts unit.
  3. Every unit's 'notes' field MUST include a one-line threat model:
     "Threats: <XSS|SQLi|CSRF|IDOR|auth-bypass|etc> mitigated by <mechanism>".
  4. Every dependency must reference an existing unit id.
  5. No cycles.
  6. ids are kebab-case slugs, e.g. 'auth-service', 'billing-stripe'.
  7. Allowed kinds: contracts | service | frontend | integration | infra | tests.

Return ONLY a JSON object matching this schema, with no prose:
{{
  "rationale": "<one paragraph>",
  "security_model": "<brief: auth strategy, RBAC roles, key threats>",
  "units": [
    {{
      "id": "kebab-case",
      "title": "Human title",
      "kind": "contracts|service|frontend|integration|infra|tests",
      "summary": "1-3 sentences",
      "deliverables": ["file or feature", "..."],
      "depends_on": ["other-unit-id"],
      "contracts_in": ["contract-id"],
      "contracts_out": ["contract-id"],
      "estimated_endpoints": 0,
      "estimated_files": 0,
      "notes": "Threats: <list> mitigated by <mechanism>"
    }}
  ]
}}

PRODUCT SPEC
============
Title: {title}
One-liner: {one_liner}

Description:
{description}

Constraints:
{constraints}

Target stack hints:
{stack}
"""

_SECURITY_UNIT_TEMPLATE = {
    "id": "security-middleware",
    "title": "Security Middleware Layer",
    "kind": "service",
    "summary": (
        "Cross-cutting security concerns: JWT auth middleware, RBAC enforcement, "
        "rate limiting (per-IP + per-user), CORS hardening, input sanitisation, "
        "security headers (CSP, HSTS, X-Frame-Options)."
    ),
    "deliverables": [
        "auth middleware (JWT verify + role check)",
        "rate limiter (Redis-backed sliding window)",
        "CORS config (allowlist-only)",
        "input sanitisation (Zod/joi schemas on all routes)",
        "security headers middleware",
        "tests/security/ unit test suite",
    ],
    "depends_on": [],
    "contracts_in": [],
    "contracts_out": ["security.schema.json"],
    "estimated_endpoints": 2,
    "estimated_files": 8,
    "notes": "Threats: auth-bypass, XSS, CSRF, SQLi, brute-force mitigated by JWT+RBAC, sanitisation, rate limiting, CSP",
}


_ROBLOX_SECURITY_UNIT_TEMPLATE = {
    "id": "roblox-anticheat",
    "title": "Roblox Anti-Cheat System",
    "kind": "service",
    "summary": (
        "Roblox-specific anti-cheat: heartbeat detection, speed/teleport detection, "
        "damage validation, client-side exploit prevention, MemoryStoreService-based "
        "session tracking."
    ),
    "deliverables": [
        "ServerScriptService: heartbeat validator",
        "ServerScriptService: speed/teleport detector",
        "ServerScriptService: damage validation",
        "ServerScriptService: exploit attempt logger",
        "ServerScriptService: session tracker (MemoryStoreService)",
        "tests/anticheat.test.lua (TestEZ suite)",
    ],
    "depends_on": [],
    "contracts_in": [],
    "contracts_out": ["anticheat.schema.json"],
    "estimated_endpoints": 0,
    "estimated_files": 6,
    "notes": "Threats: speed hacks, teleport exploits, damage manipulation, memory editing mitigated by server-side validation and heartbeat monitoring",
}


def _extract_json(text: str) -> dict:
    if not text or not text.strip():
        raise ValueError("Empty response from /think")
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        return json.loads(fence.group(1))
    start = text.find("{")
    end   = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError(f"No JSON object found in response: {text[:300]}")
    return json.loads(text[start : end + 1])


def _inject_security_unit(units: list[Unit], spec: ProjectSpec, platform: str = "generic", domains: list = None) -> list[Unit]:
    """
    Ensure a security middleware unit exists.
    If the LLM already produced one (id ends with '-security' or 'auth'), keep it.
    Otherwise inject our template as the second unit (after contracts).

    Platform-specific behavior:
    - Roblox: Luau anti-cheat instead of JWT middleware
    - Single-player games: no security unit injected
    """
    if domains is None:
        domains = []

    # Check if world_server or auth_persistence domains are present
    has_multiplayer_security = any(d in ["world_server", "auth_persistence"] for d in domains)

    # For single-player games (no multiplayer domains), don't inject security
    if not has_multiplayer_security:
        return units

    has_security = any(
        u.id.endswith("-security") or "auth" in u.id or "security" in u.id.lower()
        for u in units
    )
    if has_security:
        return units

    # Platform-specific security unit
    if platform == "roblox":
        tpl = _ROBLOX_SECURITY_UNIT_TEMPLATE
    else:
        tpl = dict(_SECURITY_UNIT_TEMPLATE)

    tpl["depends_on"] = [units[0].id] if units else []
    tpl["contracts_in"] = [units[0].contracts_out[0]] if units and units[0].contracts_out else []

    sec_unit = Unit(**tpl)
    sec_unit.domain = "auth_persistence"
    sec_unit.platform = platform

    # Inject as second unit; patch all service units to depend on security-middleware
    patched = []
    for u in units:
        if u.kind in (UnitKind.SERVICE, UnitKind.FRONTEND, UnitKind.INTEGRATION):
            if sec_unit.id not in u.depends_on and u.id != units[0].id:
                u.depends_on = list(u.depends_on) + [sec_unit.id]
            if sec_unit.contracts_out and sec_unit.contracts_out[0] not in u.contracts_in:
                u.contracts_in = list(u.contracts_in) + sec_unit.contracts_out
        patched.append(u)

    # Insert after first (contracts) unit
    return [patched[0], sec_unit] + patched[1:]


def _validate_threat_notes(units: list[Unit]) -> list[str]:
    """Return list of unit ids missing threat notes."""
    missing = []
    for u in units:
        notes = getattr(u, "notes", "") or ""
        if "threat" not in notes.lower() and "mitigated" not in notes.lower():
            missing.append(u.id)
    return missing


class DecomposeError(RuntimeError):
    pass


class Decomposer:
    def __init__(self, client: OrchestratorClient, max_retries: int = 3):
        self.client     = client
        self.max_retries = max_retries

    def plan(self, spec: ProjectSpec, platform: str = "generic", domains: list = None) -> ProjectPlan:
        """
        Plan decomposition with optional platform and domain context.

        Args:
            spec: ProjectSpec containing the project description
            platform: Target platform (e.g., 'roblox', 'godot', 'generic')
            domains: List of active domains (e.g., ['combat', 'economy'])
        """
        if domains is None:
            domains = []

        last_err: Optional[str] = None

        for attempt in range(self.max_retries + 1):
            goal = _build_goal(self, spec, last_err)
            res  = self.client.think(goal=goal, constraints=spec.constraints)
            text = res.get("response") or res.get("plan") or res.get("output") or json.dumps(res)

            try:
                raw        = _extract_json(text)
                units_raw  = raw.get("units")
                if not isinstance(units_raw, list) or not units_raw:
                    raise ValueError("'units' must be a non-empty list")

                units = [Unit(**u) for u in units_raw]

                if not units or units[0].kind != UnitKind.CONTRACTS:
                    raise ValueError("First unit must be of kind 'contracts'")

                # Phase 4: inject security unit if missing (domain and platform aware)
                units = _inject_security_unit(units, spec, platform, domains)

                # Set domain and platform on all units
                for unit in units:
                    unit.domain = self._determine_unit_domain(unit, domains)
                    unit.platform = platform

                plan = ProjectPlan(
                    spec=spec, units=units,
                    rationale=raw.get("rationale", ""),
                    security_model=raw.get("security_model", ""),
                )
                plan.topo_order()   # validates DAG — raises on cycles/missing deps
                return plan

            except Exception as e:
                last_err = f"{type(e).__name__}: {e}"
                if attempt == self.max_retries:
                    raise DecomposeError(
                        f"Decomposition failed after {self.max_retries + 1} attempts. "
                        f"Last error: {last_err}\nLast raw (truncated):\n{text[:1500]}"
                    ) from e

        raise DecomposeError("unreachable")

    def _determine_unit_domain(self, unit: Unit, domains: list) -> str:
        """
        Determine which domain a unit belongs to based on its content.
        """
        if not domains:
            return "generic"

        # Check unit title/summary for domain keywords
        unit_text = (unit.title + " " + unit.summary).lower()

        # Map keywords to domains
        domain_keywords = {
            'combat': ['combat', 'weapon', 'damage', 'attack', 'defense'],
            'economy': ['economy', 'currency', 'shop', 'trade', 'market'],
            'inventory': ['inventory', 'item', 'loot', 'equipment'],
            'ai_npcs': ['ai', 'npc', 'behavior', 'dialogue'],
            'world_server': ['world', 'server', 'network', 'multiplayer'],
            'auth_persistence': ['auth', 'login', 'session', 'jwt', 'persistence'],
            'guilds': ['guild', 'clan', 'group'],
            'nations': ['nation', 'faction', 'diplomacy'],
            'fleet': ['fleet', 'ship', 'formation'],
            'roblox_services': ['roblox', 'datastore', 'remote'],
            'roblox_monetization': ['pass', 'product', 'robux'],
            'open_world_chunks': ['chunk', 'terrain', 'biome'],
            'rts_units': ['unit', 'rts', 'army'],
            'rts_pathfinding': ['pathfinding', 'astar', 'flowfield'],
            'assets': ['asset', 'sprite', 'model', 'audio']
        }

        # Find matching domain
        for domain in domains:
            keywords = domain_keywords.get(domain, [])
            if any(keyword in unit_text for keyword in keywords):
                return domain

        # Default to first domain or generic
        return domains[0] if domains else "generic"


# ═══════════════════════════════════════════════════════════════════════════════
# Game Decomposer — CC0 merge: genre-aware game system DAG
# ═══════════════════════════════════════════════════════════════════════════════

class GameDecomposer:
    """
    Decomposes a game description into ordered build systems.
    Uses a single LLM call to produce the full dependency graph.
    Falls back to a sensible genre-appropriate default if the LLM output is unparseable.
    """

    def __init__(self):
        # Lazy imports to avoid circular deps
        self._game_genre_profile = None
        self._design_subagent = None

    def _get_genre_profile(self):
        if self._game_genre_profile is None:
            from core.game_genre_profile import get_profile, detect_genre
            self._game_genre_profile = (get_profile, detect_genre)
        return self._game_genre_profile

    def _get_design_subagent(self):
        if self._design_subagent is None:
            from core.design_subagent import DesignSubagent
            self._design_subagent = DesignSubagent
        return self._design_subagent

    async def decompose(
        self,
        title: str,
        description: str,
        platform: str,
        genre: str,
        multiplayer: bool = False,
        max_players: int = 4,
        extra_systems: list[str] = None,
    ) -> list[GameSystemUnit]:
        """
        Decompose a game into a list of GameSystemUnit in topological order.
        """
        prompt = self._build_prompt(
            title, description, platform, genre,
            multiplayer, max_players, extra_systems or [],
        )
        from core.llm import llm_call
        raw = await llm_call(prompt, max_tokens=2400)
        systems = self._parse(raw)

        if not systems:
            systems = self._fallback(platform, genre, multiplayer, max_players, extra_systems or [])

        # Topological sort
        systems = self._topo_sort(systems)
        return systems

    def _build_prompt(
        self,
        title: str,
        description: str,
        platform: str,
        genre: str,
        multiplayer: bool,
        max_players: int,
        extra_systems: list[str],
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
3. Each system must have: id (snake_case), name, description (2-3 sentences of what to build),
   depends_on (list of ids it imports from), output_files (list of file paths it produces),
   platform_layer ("backend" | "client" | "shared"), priority (int, lower = earlier).
4. Each system MUST produce at least 5 files: index.js (main logic), constants.js (all numerical values),
   handlers.js (event/message handlers), schema.js (data structures), tests/[system].test.js (basic test coverage).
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

    def _parse(self, raw: str) -> list[GameSystemUnit]:
        raw = raw.strip()
        if raw.startswith("```"):
            lines = raw.splitlines()
            raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])

        import re, json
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
                systems.append(GameSystemUnit(
                    id=item["id"],
                    name=item["name"],
                    description=item["description"],
                    depends_on=item.get("depends_on", []),
                    output_files=item.get("output_files", []),
                    platform_layer=item.get("platform_layer", "shared"),
                    priority=item.get("priority", 99),
                    platform=item.get("platform", "godot+gdscript"),
                    genre=item.get("genre", "shooter"),
                ))
            except (KeyError, TypeError):
                continue

        return systems

    def _fallback(
        self,
        platform: str,
        genre: str,
        multiplayer: bool,
        max_players: int,
        extra_systems: list[str],
    ) -> list[GameSystemUnit]:
        """Genre-appropriate default system list if LLM output fails."""
        from core.game_genre_profile import get_profile, detect_genre

        profile = get_profile(detect_genre(genre))
        systems = []

        if multiplayer:
            systems += [
                GameSystemUnit(
                    id="auth_server",
                    title="Auth Server",
                    kind=UnitKind.SERVICE,
                    summary="JWT register/login/refresh. Password hashing with bcrypt. Rate-limited endpoints. Token blacklist for logout.",
                    description="JWT register/login/refresh. Password hashing with bcrypt. Rate-limited endpoints. Token blacklist for logout.",
                    depends_on=[],
                    output_files=["server/auth.js", "server/auth_middleware.js"],
                    platform_layer="backend",
                    priority=1,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="persistence_layer",
                    title="Persistence Layer",
                    kind=UnitKind.SERVICE,
                    summary="SQLite schema (better-sqlite3). Tables: players, sessions, inventory, world_state. CRUD helpers. Postgres-compatible DDL. WAL mode for concurrent reads.",
                    description="SQLite schema (better-sqlite3). Tables: players, sessions, inventory, world_state. CRUD helpers. Postgres-compatible DDL. WAL mode for concurrent reads.",
                    depends_on=[],
                    output_files=["server/db.js", "server/schema.sql"],
                    platform_layer="backend",
                    priority=1,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="world_server",
                    title="World Server",
                    kind=UnitKind.SERVICE,
                    summary="Node.js ws WebSocket server. Room/zone management, interest management, 20 Hz tick loop. Reconnection with 30s slot hold.",
                    description="Node.js ws WebSocket server. Room/zone management, interest management (only broadcast nearby entities). 20 Hz tick loop. Reconnection with 30s slot hold. Rate limiting per connection.",
                    depends_on=["auth_server", "persistence_layer"],
                    output_files=["server/world.js", "server/rooms.js", "server/package.json"],
                    platform_layer="backend",
                    priority=2,
                    platform=platform,
                    genre=genre,
                ),
            ]

        p_map = {
            "phaser+js": "Phaser 3 (JavaScript)",
            "godot+gdscript": "Godot 4 (GDScript)",
            "roblox+lua": "Roblox (Lua)",
            "pygame": "Pygame (Python)",
        }
        p_label = p_map.get(platform, platform)

        if genre in ("shooter", "rpg", "survival", "racing", "fighting"):
            systems += [
                GameSystemUnit(
                    id="player_controller",
                    title="Player Controller",
                    kind=UnitKind.SERVICE,
                    summary=f"{p_label} player movement, input handling, animation state machine, camera follow.",
                    description=f"{p_label} player movement, input handling, animation state machine, camera follow. Smooth lerp, edge-case handling for diagonal movement and wall clipping.",
                    depends_on=["world_server"] if multiplayer else [],
                    output_files=[f"client/src/player.{_ext(platform)}"],
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="combat_system",
                    title="Combat System",
                    kind=UnitKind.SERVICE,
                    summary="Weapon firing, projectile physics, hit detection, shield/health. Server-side validation for multiplayer.",
                    description="Weapon firing, projectile physics, hit detection, shield/health. Server-side validation for multiplayer. Respawn immunity, simultaneous-kill resolution.",
                    depends_on=["player_controller"] + (["world_server"] if multiplayer else []),
                    output_files=[f"client/src/combat.{_ext(platform)}"] + (["server/combat.js"] if multiplayer else []),
                    platform_layer="shared" if multiplayer else "client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="enemy_ai",
                    title="Enemy AI",
                    kind=UnitKind.SERVICE,
                    summary="Patrol, aggro radius, pathfinding (A* or navmesh), attack patterns, difficulty scaling. Pooled enemies for performance.",
                    description="Patrol, aggro radius, pathfinding (A* or navmesh), attack patterns, difficulty scaling. Pooled enemies for performance. Boss variants.",
                    depends_on=["player_controller", "combat_system"],
                    output_files=[f"client/src/enemy.{_ext(platform)}"],
                    platform_layer="client",
                    priority=5,
                    platform=platform,
                    genre=genre,
                ),
            ]
        elif genre in ("tycoon", "idle", "simulator"):
            systems += [
                GameSystemUnit(
                    id="economy_engine",
                    title="Economy Engine",
                    kind=UnitKind.SERVICE,
                    summary="Producers, consumers, currency, upgrade tree. Tick-based income calculation. Prestige/reset system. Offline earnings catch-up.",
                    description="Producers, consumers, currency, upgrade tree. Tick-based income calculation. Prestige/reset system. Offline earnings catch-up.",
                    depends_on=[],
                    output_files=[f"client/src/economy.{_ext(platform)}"],
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="ui_system",
                    title="UI System",
                    kind=UnitKind.FRONTEND,
                    summary="HUD, shop panel, upgrade buttons, income display, notification toasts. Responsive layout for different screen sizes.",
                    description="HUD, shop panel, upgrade buttons, income display, notification toasts. Responsive layout for different screen sizes.",
                    depends_on=["economy_engine"],
                    output_files=[f"client/src/ui.{_ext(platform)}"],
                    platform_layer="client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                ),
            ]
        else:
            systems += [
                GameSystemUnit(
                    id="core_gameplay",
                    title="Core Gameplay",
                    kind=UnitKind.SERVICE,
                    summary=f"Primary game loop, player input, main mechanic implementation for {genre}. Win/lose conditions, scoring.",
                    description=f"Primary game loop, player input, main mechanic implementation for {genre}. Win/lose conditions, scoring.",
                    depends_on=[],
                    output_files=[f"client/src/gameplay.{_ext(platform)}"],
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="ui_system",
                    title="UI System",
                    kind=UnitKind.FRONTEND,
                    summary="HUD, menus, score display, game-over screen. Clean separation from game logic.",
                    description="HUD, menus, score display, game-over screen. Clean separation from game logic.",
                    depends_on=["core_gameplay"],
                    output_files=[f"client/src/ui.{_ext(platform)}"],
                    platform_layer="client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                ),
            ]

        if multiplayer:
            systems.append(GameSystemUnit(
                id="multiplayer_scaffold",
                title="Multiplayer Scaffold",
                kind=UnitKind.SERVICE,
                summary="Backend multiplayer infrastructure: auth, world server, persistence, matchmaking.",
                description="Backend multiplayer infrastructure: JWT auth server, WebSocket world server with room/zone management, SQLite persistence layer with WAL mode, matchmaking service. All production-ready with reconnection, rate limiting, and interest management.",
                depends_on=["auth_server", "persistence_layer", "world_server"],
                output_files=["server/multiplayer/index.js", "server/multiplayer/matchmaking.js", "server/multiplayer/rooms.js"],
                platform_layer="backend",
                priority=3,
                platform=platform,
                genre=genre,
            ))

            systems.append(GameSystemUnit(
                id="client_network",
                title="Client Network Layer",
                kind=UnitKind.SERVICE,
                summary="WebSocket client wrapper. Auto-reconnect with exponential backoff (max 5 retries). Message queue during disconnect. Latency display.",
                description="WebSocket client wrapper. Auto-reconnect with exponential backoff (max 5 retries). Message queue during disconnect. Latency display. Server message handlers for all game events.",
                depends_on=["world_server", "player_controller"],
                output_files=[
                    f"client/src/network/{_ext(platform)}/index.{_ext(platform)}",
                    f"client/src/network/{_ext(platform)}/constants.{_ext(platform)}",
                    f"client/src/network/{_ext(platform)}/handlers.{_ext(platform)}",
                    f"client/src/network/{_ext(platform)}/schema.{_ext(platform)}",
                    f"tests/network.test.{_ext(platform)}",
                ],
                platform_layer="client",
                priority=4,
                platform=platform,
                genre=genre,
            ))

        # Add genre-specific injected systems based on profile
        if getattr(profile, "has_economy", False):
            systems.append(GameSystemUnit(
                id="economy_simulator",
                title="Economy Simulator",
                kind=UnitKind.SERVICE,
                summary="Monte Carlo economy progression simulation. Validates currency flow, upgrade pricing, inflation curves across 1000+ virtual players.",
                description="Monte Carlo economy progression simulation. Validates currency flow, upgrade pricing, inflation curves across 1000+ virtual players.",
                depends_on=["economy_engine"] if "economy_engine" in [s.id for s in systems] else ["core_gameplay"],
                output_files=["server/economy_sim.py", "reports/economy_report.json"],
                platform_layer="backend",
                priority=10,
                platform=platform,
                genre=genre,
            ))

        # Inject balance_validator for genres with combat formulas
        if genre in ("shooter", "rpg", "survival", "fighting", "moba", "battle_royale", "space_mmo"):
            systems.append(GameSystemUnit(
                id="balance_validator",
                title="Balance Validator",
                kind=UnitKind.SERVICE,
                summary="Monte Carlo combat simulation across all weapon/ability combinations. Detects dominant strategies, TTK outliers, and progression pacing issues.",
                description="Monte Carlo combat simulation across all weapon/ability combinations. Detects dominant strategies, TTK outliers, and progression pacing issues.",
                depends_on=["combat_system"] if "combat_system" in [s.id for s in systems] else ["core_gameplay"],
                output_files=["server/balance_validator.py", "reports/balance_report.json"],
                platform_layer="backend",
                priority=10,
                platform=platform,
                genre=genre,
            ))

        # Add extra user-requested systems
        for extra in extra_systems:
            systems.append(GameSystemUnit(
                id=extra,
                title=extra.replace("_", " ").title(),
                kind=UnitKind.SERVICE,
                summary=f"User-requested system: {extra}. Implementation details per genre conventions.",
                description=f"User-requested system: {extra}. Implementation details per genre conventions.",
                depends_on=[],
                output_files=[f"client/src/{extra}.{_ext(platform)}"],
                platform_layer="shared",
                priority=50,
                platform=platform,
                genre=genre,
            ))

        # DesignSubagent as system 0 (runs before any code system)
        design_subagent = GameSystemUnit(
            id="design_subagent",
            title="Design Subagent",
            kind=UnitKind.SERVICE,
            summary="Generates genre-aware color palette, HUD layout, typography, and asset prompts. Output consumed by ALL downstream systems for visual consistency.",
            description="Generates genre-aware color palette, HUD layout, typography, and asset prompts. Output consumed by ALL downstream systems for visual consistency.",
            depends_on=[],
            output_files=["design/spec.json", "design/palette.json", "design/hud_layout.json", "design/asset_prompts.json"],
            platform_layer="shared",
            priority=0,
            platform=platform,
            genre=genre,
            patch_budget=0,
            verify_after_build=False,
        )
        systems.insert(0, design_subagent)

        # Integration pass always last
        systems.append(GameSystemUnit(
            id="integration_pass",
            title="Integration Pass",
            kind=UnitKind.INTEGRATION,
            summary="Wire all systems together. Ensure all imports resolve. Add entry point (index.js / main scene). Write README with setup instructions, env vars, and deploy guide.",
            description="Wire all systems together. Ensure all imports resolve. Add entry point (index.js / main scene). Write README with setup instructions, env vars, and deploy guide.",
            depends_on=[s.id for s in systems],
            output_files=["README.md", "docker-compose.yml", "package.json"] + (["server/index.js", "server/constants.js"] if multiplayer else [f"client/src/index.{_ext(platform)}", f"client/src/constants.{_ext(platform)}"]),
            platform_layer="shared",
            priority=99,
            platform=platform,
            genre=genre,
            patch_budget=0,
            verify_after_build=False,
        ))

        return systems

    def _topo_sort(self, systems: list[GameSystemUnit]) -> list[GameSystemUnit]:
        """Kahn's algorithm — stable sort preserving priority within same depth."""
        by_id = {s.id: s for s in systems}
        in_degree = {s.id: 0 for s in systems}
        dependents: dict[str, list[str]] = {s.id: [] for s in systems}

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


def apply_roblox_decomposition_rules(units: List[Unit], platform: str = "roblox") -> List[Unit]:
    """
    Apply Roblox-specific decomposition rules.

    Rules:
    - Every script unit must be tagged with its Studio service
    - DataStore units always go in ServerScriptService
    - RemoteEvent/RemoteFunction units go in ReplicatedStorage
    - Anti-cheat units go in ServerScriptService only
    """
    if platform != "roblox":
        return units

    service_mapping = {
        'datastore': 'ServerScriptService',
        'anticheat': 'ServerScriptService',
        'remote': 'ReplicatedStorage',
        'security': 'ServerScriptService',
        'auth': 'ServerScriptService'
    }

    tagged_units = []
    for unit in units:
        # Determine service based on unit content
        unit_text = (unit.title + " " + unit.summary).lower()

        service = "ServerScriptService"  # Default
        if "datastore" in unit_text:
            service = "ServerScriptService"
        elif "remote" in unit_text or "event" in unit_text or "function" in unit_text:
            service = "ReplicatedStorage"
        elif "anticheat" in unit_text or "security" in unit_text:
            service = "ServerScriptService"
        elif "gui" in unit_text or "ui" in unit_text:
            service = "StarterGui"
        elif "player" in unit_text or "client" in unit_text:
            service = "StarterPlayerScripts"

        # Add studio_service tag
        unit.notes += f"\n[StudioService: {service}]"
        tagged_units.append(unit)

    return tagged_units


def apply_rts_decomposition_rules(units: List[Unit], genres: List[str] = None) -> List[Unit]:
    """
    Apply RTS-specific decomposition rules.

    Rules:
    - Decompose into mandatory RTS units in dependency order
    - Ensure all RTS-specific systems are present
    """
    if genres is None:
        genres = []

    if "rts" not in genres and "real-time strategy" not in genres:
        return units

    # Check for mandatory RTS units
    rts_units_present = {
        'grid_system': False,
        'pathfinding_system': False,
        'unit_registry': False,
        'unit_controller': False,
        'fog_of_war_system': False,
        'resource_system': False,
        'building_system': False,
        'tech_tree': False,
        'ai_opponent': False,
        'hud_system': False
    }

    for unit in units:
        unit_id = unit.id.lower()
        for rts_unit in rts_units_present:
            if rts_unit in unit_id:
                rts_units_present[rts_unit] = True

    # Add missing RTS units
    missing_rts_units = [unit_id for unit_id, present in rts_units_present.items() if not present]

    if missing_rts_units:
        # Add RTS units with proper dependencies
        rts_templates = {
            'grid_system': {
                'id': 'grid_system',
                'title': 'RTS Grid System',
                'kind': 'service',
                'summary': 'Map grid, obstacle map, terrain types for RTS gameplay',
                'depends_on': [],
                'priority': 10
            },
            'pathfinding_system': {
                'id': 'pathfinding_system',
                'title': 'Pathfinding System',
                'kind': 'service',
                'summary': 'A* pathfinding for RTS units',
                'depends_on': ['grid_system'],
                'priority': 20
            },
            'unit_registry': {
                'id': 'unit_registry',
                'title': 'Unit Registry',
                'kind': 'service',
                'summary': 'Stat definitions for all RTS unit types',
                'depends_on': [],
                'priority': 30
            },
            'unit_controller': {
                'id': 'unit_controller',
                'title': 'Unit Controller',
                'kind': 'service',
                'summary': 'Move, attack, formation, supply cap enforcement',
                'depends_on': ['grid_system', 'unit_registry'],
                'priority': 40
            },
            'resource_system': {
                'id': 'resource_system',
                'title': 'Resource System',
                'kind': 'service',
                'summary': 'Gather rates, storage, economy management',
                'depends_on': [],
                'priority': 50
            },
            'building_system': {
                'id': 'building_system',
                'title': 'Building System',
                'kind': 'service',
                'summary': 'Construction, tech unlocks',
                'depends_on': ['resource_system'],
                'priority': 60
            },
            'tech_tree': {
                'id': 'tech_tree',
                'title': 'Tech Tree',
                'kind': 'service',
                'summary': 'Technology progression and unlocks',
                'depends_on': ['resource_system', 'building_system'],
                'priority': 70
            },
            'ai_opponent': {
                'id': 'ai_opponent',
                'title': 'AI Opponent',
                'kind': 'service',
                'summary': 'AI behavior for RTS opponents',
                'depends_on': ['unit_controller', 'tech_tree'],
                'priority': 80
            },
            'hud_system': {
                'id': 'hud_system',
                'title': 'HUD System',
                'kind': 'frontend',
                'summary': 'Minimap, unit selection, command panel',
                'depends_on': ['unit_controller'],
                'priority': 90
            }
        }

        # Add missing units
        for unit_id in missing_rts_units:
            if unit_id in rts_templates:
                template = rts_templates[unit_id]
                unit = Unit(
                    id=template['id'],
                    title=template['title'],
                    kind=template['kind'],
                    summary=template['summary'],
                    deliverables=[f"{template['id']}.py"],
                    depends_on=template['depends_on'],
                    contracts_in=[],
                    contracts_out=[],
                    estimated_endpoints=0,
                    estimated_files=1,
                    notes="RTS-specific unit",
                    domain="rts_units",
                    platform="generic"
                )
                units.append(unit)

    return units


def apply_open_world_decomposition_rules(units: List[Unit], genres: List[str] = None) -> List[Unit]:
    """
    Apply open world-specific decomposition rules.
    """
    if genres is None:
        genres = []

    if "open_world" not in genres and "open world" not in genres:
        return units

    # Check for open world units
    open_world_units = ['chunk_loader', 'biome_generator', 'poi_spawner', 'lod_controller']
    present_units = [unit.id for unit in units]

    for ow_unit in open_world_units:
        if ow_unit not in present_units:
            # Add missing open world unit
            unit = Unit(
                id=ow_unit,
                title=ow_unit.replace('_', ' ').title(),
                kind='service',
                summary=f'Open world {ow_unit} system',
                deliverables=[f"{ow_unit}.py"],
                depends_on=[],
                contracts_in=[],
                contracts_out=[],
                estimated_endpoints=0,
                estimated_files=1,
                notes="Open world-specific unit",
                domain="open_world_chunks",
                platform="generic"
            )
            units.append(unit)

            # Set dependencies
            if ow_unit == 'chunk_loader':
                unit.depends_on = ['biome_generator']

    return units


def _build_goal(decomposer, spec: ProjectSpec, last_err: Optional[str]) -> str:
        body = _PROMPT.format(
            title=spec.title,
            one_liner=spec.one_liner,
            description=spec.description,
            constraints="\n".join(f"  - {c}" for c in spec.constraints) or "  - (none)",
            stack="\n".join(f"  - {k}: {v}" for k, v in spec.target_stack.items()) or "  - (no preference)",
        )
        if last_err:
            body += (
                f"\n\nPREVIOUS ATTEMPT FAILED VALIDATION: {last_err}\n"
                "CRITICAL: Return ONLY valid JSON matching the schema. No prose, no apologies.\n"
                "CRITICAL: First unit MUST be 'contracts' kind. Security unit MUST be second."
            )
        return body
