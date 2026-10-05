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

    async def plan(self, spec: ProjectSpec, platform: str = "generic", domains: list = None) -> ProjectPlan:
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
            res  = await self.client.think(goal=goal, constraints=spec.constraints)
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
                    unit.genre = getattr(spec, 'genre', '') or platform

                plan = ProjectPlan(
                    spec=spec, units=units,
                    rationale=raw.get("rationale", ""),
                    security_model=raw.get("security_model", ""),
                )
                plan.topo_order()   # validates DAG — raises on cycles/missing deps

                # Quality Layer 1: Platform validation
                from .quality import validate_platform_match, enforce_platform_on_units
                user_spec_text = f"{spec.title} {spec.one_liner} {spec.description}"
                platform_check = validate_platform_match(user_spec_text, units)

                if not platform_check.valid:
                    # Hard fail on platform mismatch
                    raise DecomposeError(
                        f"Platform validation failed: {' '.join(platform_check.errors)}"
                    )

                if platform_check.errors:
                    # Soft warnings
                    print(f"[conductor] ⚠️  Platform validation warnings:")
                    for err in platform_check.errors:
                        print(f"  {err}")

                # If platform was detected from spec but not set, enforce it
                if platform_check.requested_platform and platform == "generic":
                    print(f"[conductor] 🔧 Enforcing platform: {platform_check.requested_platform}")
                    enforce_platform_on_units(units, platform_check.requested_platform)
                    platform = platform_check.requested_platform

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

    def _classify_scale(
        self,
        description: str,
        genre: str,
        multiplayer: bool,
        max_players: int,
    ) -> dict:
        """
        Classify game scale before decomposition.
        Returns a dict with tier, unit_count_range, files_per_unit, max_tokens.
        """
        desc_lower = description.lower()
        word_count = len(description.split())

        # max_players is None for solo builds — coerce to a numeric capacity so
        # the tier comparisons below never TypeError. (multip layer bool is
        # already handled as a flag.)
        player_capacity = int(max_players or 0)

        # Signal detection
        has_economy = any(w in desc_lower for w in ["economy", "market", "trade", "currency", "shop", "buy", "sell"])
        has_factions = any(w in desc_lower for w in ["guild", "faction", "nation", "clan", "alliance"])
        has_open_world = any(w in desc_lower for w in ["open world", "open-world", "sandbox", "procedural", "biome", "chunk"])
        has_persistence = any(w in desc_lower for w in ["save", "persist", "account", "login", "profile", "progress"])
        has_multiple_services = any(w in desc_lower for w in ["microservice", "service", "server", "backend", "database"])
        # Whole words only: "mmo" is inside "ammo", which every shooter spec
        # mentions, and rated small zombie shooters as MMOs (21 units, guild and
        # trade systems, integration_pass never approved).
        is_mmo = bool(re.search(r"\b(?:mmo|mmorpg|massively|persistent world|thousands|10,000|millions)\b", desc_lower))
        system_count_hint = sum(1 for w in [
            "combat", "inventory", "economy", "quest", "crafting", "building",
            "trading", "faction", "guild", "world", "auth", "chat", "matchmaking",
            "leaderboard", "achievement", "progression", "physics", "ai", "npc"
        ] if re.search(r"\b" + re.escape(w) + (r"\b" if w == "ai" else ""), desc_lower))

        # An explicit size in the request wins over keyword counting (45777d31:
        # "a medium-sized platformer with three levels" counted 0 system words
        # and was built and templated as small).
        _explicit = re.search(r"\b(small|medium|large)[- ](?:sized?|scaled?)\b", desc_lower)
        explicit = _explicit.group(1) if _explicit else None
        _words = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
        _lv = re.search(r"\b(\d+|two|three|four|five|six|seven|eight|nine|ten)\s+(?:\w+\s+)?(?:levels|stages|worlds|zones)\b", desc_lower)
        level_count = (int(_lv.group(1)) if _lv.group(1).isdigit() else _words[_lv.group(1)]) if _lv else 0

        # MMO tier
        if is_mmo or (player_capacity >= 500) or (has_factions and has_economy and multiplayer):
            return {
                "tier": 4,
                "name": "mmo",
                "unit_count_min": 18,
                "unit_count_max": 25,
                "files_per_unit": 10,
                "max_tokens": 6000,
            }

        # Large tier
        if explicit == "large" or (explicit is None and (
                (system_count_hint >= 8) or (has_open_world and multiplayer) or (player_capacity >= 50 and has_economy))):
            return {
                "tier": 3,
                "name": "large",
                "unit_count_min": 12,
                "unit_count_max": 18,
                "files_per_unit": 7,
                "max_tokens": 4800,
            }

        # Medium tier
        if explicit == "medium" or (explicit is None and (
                (multiplayer and has_persistence) or (system_count_hint >= 4) or (player_capacity >= 10)
                or level_count >= 3)):
            return {
                "tier": 2,
                "name": "medium",
                "unit_count_min": 8,
                "unit_count_max": 12,
                "files_per_unit": 5,
                "max_tokens": 3600,
            }

        # Small tier
        if explicit == "small" or (system_count_hint >= 2) or multiplayer or has_persistence or (word_count >= 50):
            return {
                "tier": 1,
                "name": "small",
                "unit_count_min": 5,
                "unit_count_max": 8,
                "files_per_unit": 5,
                "max_tokens": 2800,
            }

        # Micro tier
        return {
            "tier": 0,
            "name": "micro",
            "unit_count_min": 3,
            "unit_count_max": 5,
            "files_per_unit": 3,
            "max_tokens": 2000,
        }

    def _required_units(
        self,
        platform: str,
        genre: str,
        multiplayer: bool,
        tier: int,
    ) -> list[str]:
        """
        Returns list of unit IDs that MUST be present.
        Missing any triggers a re-prompt before fallback.
        """
        required = ["design_subagent", "integration_pass"]

        # Multiplayer always needs backend
        if multiplayer:
            required += ["auth_server", "world_server", "persistence_layer"]

        # Genre-specific requirements by tier
        if genre in ("shooter", "rpg", "survival", "racing", "fighting",
                     "platformer", "battle_royale", "moba", "space_mmo"):
            required.append("player_controller")
            if tier >= 1:
                required.append("combat_system")
            if tier >= 2:
                required.append("enemy_ai")

        if genre == "platformer":
            required.append("level_system")

        if genre in ("tycoon", "idle", "simulator"):
            required.append("economy_engine")
            required.append("ui_system")

        if genre in ("rts", "real-time strategy"):
            required += ["grid_system", "pathfinding_system", "unit_controller"]

        if genre in ("space_mmo",) or tier >= 4:
            required += ["combat_system", "economy_engine", "player_controller"]
            if multiplayer:
                required += ["matchmaking", "chat_system"]

        if genre == "open_world" or (tier >= 3 and "world" in genre):
            required += ["chunk_loader", "biome_generator"]

        return list(dict.fromkeys(required))  # deduplicate preserving order

    def _check_required_units(
        self,
        systems: list[GameSystemUnit],
        required: list[str],
    ) -> list[str]:
        """Returns list of required unit IDs that are missing."""
        present_ids = {s.id for s in systems}
        return [r for r in required if r not in present_ids]

    async def decompose(
        self,
        title: str,
        description: str,
        platform: str,
        genre: str,
        multiplayer: bool = False,
        max_players: int = 4,
        extra_systems: list[str] = None,
    ) -> tuple[list[GameSystemUnit], dict]:
        """
        Decompose a game into (topologically-ordered GameSystemUnits, frontend_plan).
        Scale-aware: classifies game size first, then constrains decomposition accordingly.
        """
        extra_systems = extra_systems or []

        # Step 1: classify scale
        scale = self._classify_scale(description, genre, multiplayer, max_players)

        # Step 2: get required units for this game
        required = self._required_units(platform, genre, multiplayer, scale["tier"])

        # Step 3a: derive the frontend scene graph (frontend_plan contract) so
        # the decomposer prompt can specify the exact scenes/UI pages the game
        # will have BEFORE any code is written. This is what lets a Godot or
        # Phaser build decompose "how many scenes / UI pages" a spec needs.
        frontend_plan = self._derive_frontend_plan(genre, platform, scale, description)

        # Step 3b: build scale-aware prompt
        prompt = self._build_prompt(
            title, description, platform, genre,
            multiplayer, max_players, extra_systems, scale, required, frontend_plan,
        )

        # Step 4: LLM call with scale-appropriate token budget
        from core.llm import llm_call
        raw = await llm_call(prompt, max_tokens=scale["max_tokens"])
        systems = self._parse(raw, platform, genre, multiplayer)

        # Step 5: validate required units
        if systems:
            missing = self._check_required_units(systems, required)
            if missing:
                # One re-prompt with explicit missing list
                retry_prompt = (
                    prompt +
                    f"\n\nCRITICAL: Your previous response was missing these required systems: {missing}.\n"
                    f"You MUST include ALL of them. Return the COMPLETE list again with these systems added.\n"
                    f"Do not remove any systems from your previous response. Only add the missing ones."
                )
                raw2 = await llm_call(retry_prompt, max_tokens=scale["max_tokens"])
                systems2 = self._parse(raw2, platform, genre, multiplayer)
                if systems2 and not self._check_required_units(systems2, required):
                    systems = systems2
                else:
                    # Re-prompt failed — use fallback and merge LLM systems on top
                    fallback_systems = self._fallback(platform, genre, multiplayer, max_players, extra_systems, scale)
                    # Keep any LLM systems that aren't in fallback
                    fallback_ids = {s.id for s in fallback_systems}
                    extra_llm = [s for s in (systems2 or systems) if s.id not in fallback_ids]
                    systems = fallback_systems + extra_llm
        else:
            systems = self._fallback(platform, genre, multiplayer, max_players, extra_systems, scale)

        # Step 6: ensure every unit has non-empty, scale-appropriate output_files
        # using the platform's extension (LLM-emitted units often leave
        # output_files=[] — e.g. matchmaking/chat/faction — and the fallback was
        # hard-coding ".js" for backend units regardless of platform).
        systems = self._demote_non_scene_files(systems, platform, frontend_plan)
        systems = self._backfill_output_files(systems, platform, scale)

        # Step 7: ensure design_subagent and integration_pass always present
        systems = self._ensure_bookend_units(systems, platform, genre, multiplayer)

        # Step 8: topological sort
        systems = self._topo_sort(systems)

        # Step 9: attach the first-class frontend scene plan. The scene graph
        # travels with the plan (ProjectPlan.frontend_plan) so the gate and the
        # node.js play-agent can validate scene flow against it later.
        return systems, frontend_plan

    def _build_prompt(
        self,
        title: str,
        description: str,
        platform: str,
        genre: str,
        multiplayer: bool,
        max_players: int,
        extra_systems: list[str],
        scale: dict,
        required: list[str],
        frontend_plan: dict | None = None,
    ) -> str:
        p_map = {
            "phaser+js": (
                "Phaser 3 (JavaScript). Files: .js extension. "
                "Each system produces: systems/{id}/index.js, systems/{id}/constants.js, "
                "systems/{id}/handlers.js, systems/{id}/schema.js, tests/{id}.test.js"
            ),
            "godot+gdscript": (
                "Godot 4 (GDScript). Files: .gd extension. "
                "Each system produces: {id}/{id}.gd, {id}/constants.gd, "
                "{id}/signals.gd, {id}/state.gd, tests/{id}_test.gd"
            ),
            "roblox+lua": (
                "Roblox Studio (Lua). Files: .lua extension. "
                "Each system produces scripts tagged by Studio service. "
                "Each system: ServerScriptService/{id}.lua, ReplicatedStorage/{id}_shared.lua, "
                "StarterPlayerScripts/{id}_client.lua (if client-side), tests/{id}.test.lua"
            ),
            "pygame": (
                "Pygame (Python). Files: .py extension. "
                "Each system produces: {id}/__init__.py, {id}/core.py, "
                "{id}/constants.py, {id}/handlers.py, tests/test_{id}.py"
            ),
        }
        platform_guidance = p_map.get(platform, f"{platform} native format, 5 files per system minimum.")

        multi_note = ""
        if multiplayer:
            multi_note = (
                f"\nThis is a MULTIPLAYER game supporting up to {max_players} players.\n"
                "REQUIRED BACKEND SYSTEMS — you MUST include ALL THREE with NO exceptions:\n"
                "  - auth_server (priority 1, platform_layer: backend): JWT register/login/refresh, bcrypt, rate limiting\n"
                "  - persistence_layer (priority 1, platform_layer: backend): SQLite schema, CRUD helpers, WAL mode\n"
                "  - world_server (priority 2, platform_layer: backend): WebSocket server, room management, 20Hz tick loop\n"
                "These three must have no cross-dependencies between them."
            )

        required_note = (
            f"\nREQUIRED SYSTEMS — your response MUST include ALL of these IDs:\n"
            + "\n".join(f"  - {r}" for r in required if r not in ("design_subagent", "integration_pass"))
            + "\nDo not omit any of these. design_subagent and integration_pass will be injected automatically."
        ) if len(required) > 2 else ""

        extra_note = (
            f"\nAdditional systems requested: {', '.join(extra_systems)}."
            if extra_systems else ""
        )

        unit_count_note = (
            f"\nSCALE: This is a {scale['name']} game. "
            f"Produce {scale['unit_count_min']}–{scale['unit_count_max']} systems. "
            f"Each system must produce exactly {scale['files_per_unit']} files minimum."
        )

        plan_note = ""
        if frontend_plan:
            plan_note = (
                "\nFRONTEND_SCENE_PLAN (REQUIRED — the frontend MUST implement exactly these "
                "scenes; do not invent or omit any):\n"
                + json.dumps(frontend_plan, indent=2)
                + "\nThe boot scene is the first scene the player sees. Each scene's "
                "transitions_to lists the scene keys that scene may navigate to. "
                "Overlays are persistent HUD/panels shown above scenes. Only a system that "
                "implements a scene from this plan lists a scene file, named after that scene "
                f"(for {frontend_plan['engine']}: scenes as .tscn/.gd, scripts "
                f"as .gd; for phaser: src/scenes/<scene_key>.js). A system that is not a scene "
                "(physics, spawner, manager, state, audio, input, AI) lists plain modules under "
                "systems/<id>/ and never a scene file: it is a class the scenes call, not a "
                "Phaser Scene (a Scene under an invented key fails the scene-flow check). The unit producing the boot "
                "scene MUST declare the boot entrypoint file for your engine "
                "(Godot: a scene containing the boot scene + a game.gd autoload; "
                "Phaser: src/main.js creating a new Phaser.Game whose scene config "
                "array references EVERY scene key from this plan)."
            )

        return f"""You are an expert game architect. Decompose the following game into self-contained build systems.

Game Title: {title}
Genre: {genre}
Platform: {platform}
Description: {description}
{multi_note}
{required_note}
{extra_note}
{unit_count_note}

Platform file format: {platform_guidance}

Rules:
1. Each system is ONE coherent unit of functionality.
2. Each system must have:
   - id (snake_case, unique)
   - name (human readable title)
   - description (3-4 sentences: what to build, error handling, edge cases, security concerns)
   - depends_on (list of system ids this imports from)
   - output_files (list of exact file paths this system produces — minimum {scale['files_per_unit']} files)
   - platform_layer ("backend" | "client" | "shared")
   - priority (integer, lower = built earlier; dependencies always have lower priority than dependents)
3. Dependencies must have lower priority numbers than the systems depending on them.
4. integration_pass must always be last (priority 99) and depend on all other systems.
5. Production quality: every system description must specify error handling, input validation, and edge cases.
6. Do NOT include design_subagent or integration_pass — these are injected automatically.
7. Return ONLY a JSON array. No markdown fences, no prose, no explanation. Every system's
description must reference its scene keys from the FRONTEND_SCENE_PLAN above where
applicable (e.g. "the galaxy_map scene (boot) renders..." / "implements the combat_hud overlay").

Example system entry:
{{
  "id": "combat_system",
  "name": "Combat System",
  "description": "Weapon firing, projectile physics, hit detection, shield/health. Server-side validation prevents client-side cheating. Handles simultaneous kills, respawn immunity (2s), out-of-bounds projectile cleanup. Rate-limited to prevent spam. All damage values from constants.js — never hardcoded.",
  "depends_on": ["player_controller", "world_server"],
  "output_files": ["systems/combat/index.js", "systems/combat/constants.js", "systems/combat/handlers.js", "systems/combat/schema.js", "tests/combat.test.js"],
  "platform_layer": "shared",
  "priority": 3
}}""".strip()

    def _derive_frontend_plan(
        self,
        genre: str,
        platform: str,
        scale: dict,
        description: str,
    ) -> dict:
        """Build the frontend scene-graph contract the decomposer prompt emits.

        Starts from the genre's canonical FrontendPlan (deterministic floor),
        then refines scene membership from the actual spec text via
        `scene_planner.refine_plan` (Task 36) when available. `engine` is the
        resolved frontend engine (godot/phaser/threejs/...), not the platform
        string — frontend_plan is engine-agnostic. The LLM then decomposes to
        exactly the declared scene inventory instead of improvising one.
        """
        from core.game_genre_profile import get_profile, detect_genre, PROFILES, FrontendScene

        # `genre` may be a known canonical key OR an LLM "Best Guess" label.
        # get_profile() falls back to an empty default profile for unknown keys —
        # map those through detect_genre so we land on a real genre plane.
        resolved = get_profile(genre if genre in PROFILES else detect_genre(genre or ""))
        plan = resolved.frontend_plan
        # Unknown/unclassified genre → seed a minimal floor so the plan is never
        # empty (every game has at least a boot scene, whatever its engine).
        if not plan.scenes:
            plan = type(plan)(
                scenes=[FrontendScene(key="main_menu")],
                boot="main_menu",
                engine=resolved.frontend_engine or "godot",
                scale=scale.get("name", "small"),
            )

        # Optional spec-driven refinement (scene_planner, Task 36): a game whose
        # description names extra pages/scenes not in the genre baseline can add
        # them here — still validated as scene keys with the boot intact.
        specification = {"genre": resolved.genre, "description": description, "plan": plan.to_dict()}
        try:
            from core.scene_planner import refine_plan
            refined = refine_plan(specification)
            if refined and refined.get("scenes"):
                plan = type(plan)(**{**plan.to_dict(), **refined})
        except (ImportError, Exception):
            pass  # scene_planner optional — genre baseline is the floor.

        # An explicit size in the request beats the genre profile's default
        # (f9b5c58c asked for a large tower defense; the wave_defense profile's
        # "medium" won and the build got the medium add-on set).
        _asked = re.search(r"\b(small|medium|large)[- ](?:sized?|scaled?)\b", (description or "").lower())
        if _asked:
            import dataclasses
            plan = dataclasses.replace(plan, scale=_asked.group(1))
        base_scale = plan.scale or "small"
        targets = {"small": (3, 6), "medium": (5, 9), "large": (7, 14)}.get(
            base_scale, (3, 6)
        )
        scenes = plan.to_dict()["scenes"]
        boot = plan.boot
        # Browser Phaser games load their assets in a dedicated preloader scene
        # that then starts the first real screen (asset_system builds it, the
        # proven template does the same). Without it declared, a correct
        # preloader registered under 'preloader' failed scene_flow as an
        # "unknown scene key" (4d48e4b7 asset_system, hard-parked).
        # Gate on the requested platform: the genre profile's frontend_engine
        # says "phaser" for a platformer even when the build targets Godot.
        is_phaser = any(t in (platform or "").lower() for t in ("phaser", "javascript", "web", "html"))
        # a1bceab2 (puzzle): the genre profile had only main_menu, so the plan
        # was preloader+main_menu (below its own min_scenes) and the game ran
        # inside a scene keyed 'main_menu' with no menu, no game over and no
        # template screens. Every Phaser family template uses main_menu ->
        # game -> game_over; guarantee that flow.
        if is_phaser:
            # Genre profiles carry multiplayer-template screens (tower_defense:
            # hero_select, shop, scoreboard; card_game: matchmaking, collection).
            # A browser game gets the core flow plus only the screens its
            # description asks for.
            _desc = (description or "").lower()
            _core = {boot, "preloader", "main_menu", "game", "game_over"}
            scenes = [sc for sc in scenes if str(sc.get("key", "")) in _core or any(
                len(w) > 3 and w not in ("screen", "scene", "game", "menu", "over", "main", "view", "mode", "select")
                and w in _desc for w in re.split(r"[_\W]+", str(sc.get("key", "")).lower()))]
            _kept = {str(sc.get("key", "")) for sc in scenes}
            for sc in scenes:
                sc["transitions_to"] = [t for t in sc.get("transitions_to") or [] if t in _kept]
            keys = [str(sc.get("key", "")) for sc in scenes]
            # victory/results screens are not where the game is played (75f6700d:
            # main_menu -> victory, and no game scene was ever declared).
            play = [k for k in keys if k not in ("main_menu", "game_over") and not re.search(
                r"boot|preload|menu|over|pause|setting|credit|hud|victory|win|result|complete|end|leaderboard|shop|collection|select", k, re.I)]
            play.sort(key=lambda k: 0 if re.search(r"game|play|battle|fight|level|arena|race|track|board|dungeon|field", k, re.I) else 1)
            flow = [("main_menu", ["game" if not play else play[0]]),
                    ("game", ["game_over"]), ("game_over", ["main_menu"])]
            for key, to in flow:
                if key == "game" and play:
                    continue
                if key not in keys:
                    scenes.append({"key": key, "transitions_to": to, "api_deps": []})
                    keys.append(key)
            for sc in scenes:
                if sc.get("key") == "main_menu":
                    _p = play[0] if play else "game"
                    sc["transitions_to"] = [_p] + [t for t in sc.get("transitions_to") or [] if t != _p]
        if is_phaser and not any(
            re.search(r"boot|preload", str(sc.get("key", "")), re.I) for sc in scenes
        ):
            scenes = [{"key": "preloader", "transitions_to": [boot] if boot else [], "api_deps": []}] + scenes
            boot = "preloader"
        return {
            "engine": "phaser" if is_phaser else resolved.frontend_engine,
            "platform": platform,
            "scale": plan.scale or scale.get("name", "small"),
            "boot": boot,
            "scenes": scenes,
            "min_scenes": targets[0],
            "max_scenes": targets[1],
        }

    def _parse(self, raw: str, platform: str, genre: str, multiplayer: bool) -> list[GameSystemUnit]:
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
                    title=item["name"],
                    kind=UnitKind.SERVICE,
                    summary=item["description"],
                    deliverables=item.get("output_files", []),
                    depends_on=item.get("depends_on", []),
                    contracts_in=[],
                    contracts_out=[],
                    estimated_endpoints=0,
                    estimated_files=len(item.get("output_files", [])),
                    notes="",
                    platform=platform,
                    genre=genre,
                    platform_layer=item.get("platform_layer", "shared"),
                    output_files=item.get("output_files", []),
                    patch_budget=12,
                    verify_after_build=True,
                    priority=item.get("priority", 99),
                    description=item["description"],
                    extra={},
                    external_dependencies=[],
                    multiplayer=multiplayer,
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
        scale: dict,
    ) -> list[GameSystemUnit]:
        """
        Genre and scale-appropriate default system list.
        Called when LLM decomposition fails or produces incomplete output.
        """
        from core.game_genre_profile import get_profile, detect_genre
        profile = get_profile(detect_genre(genre))

        p_map = {
            "phaser+js": "Phaser 3 (JavaScript)",
            "godot+gdscript": "Godot 4 (GDScript)",
            "roblox+lua": "Roblox (Lua)",
            "pygame": "Pygame (Python)",
        }
        p_label = p_map.get(platform, platform)
        n = scale["files_per_unit"]  # files per unit for this scale

        def files(system_id: str, ext: str, count: int) -> list[str]:
            """Generate the correct number of output files for a system at this scale."""
            base = [
                f"systems/{system_id}/index.{ext}",
                f"systems/{system_id}/constants.{ext}",
                f"systems/{system_id}/handlers.{ext}",
                f"systems/{system_id}/schema.{ext}",
                f"tests/{system_id}.test.{ext}",
            ]
            if count >= 7:
                base += [
                    f"systems/{system_id}/events.{ext}",
                    f"systems/{system_id}/validators.{ext}",
                ]
            if count >= 10:
                base += [
                    f"systems/{system_id}/middleware.{ext}",
                    f"systems/{system_id}/types.{ext}",
                    f"systems/{system_id}/utils.{ext}",
                ]
            return base[:count]

        ext = _ext(platform)
        systems = []

        # ── Backend systems (multiplayer only) ──────────────────────────────────
        if multiplayer:
            systems += [
                GameSystemUnit(
                    id="auth_server",
                    title="Auth Server",
                    kind=UnitKind.SERVICE,
                    summary="JWT register/login/refresh. bcrypt password hashing. Rate-limited endpoints. Token blacklist for logout.",
                    description="JWT register/login/refresh. bcrypt password hashing. Rate-limited endpoints (10 req/min on auth). Token blacklist for logout. Refresh token rotation. Returns 401 on invalid, 429 on rate limit.",
                    depends_on=[],
                    output_files=files("auth_server", ext, n),
                    platform_layer="backend",
                    priority=1,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
                GameSystemUnit(
                    id="persistence_layer",
                    title="Persistence Layer",
                    kind=UnitKind.SERVICE,
                    summary="SQLite schema (better-sqlite3). Tables: players, sessions, inventory, world_state. CRUD helpers. WAL mode.",
                    description="SQLite schema (better-sqlite3). Tables: players, sessions, inventory, world_state. CRUD helpers with prepared statements. Postgres-compatible DDL. WAL mode for concurrent reads. Migrations table for schema versioning.",
                    depends_on=[],
                    output_files=files("persistence_layer", ext, n),
                    platform_layer="backend",
                    priority=1,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
                GameSystemUnit(
                    id="world_server",
                    title="World Server",
                    kind=UnitKind.SERVICE,
                    summary="Node.js WebSocket server. Room/zone management, interest management, 20Hz tick loop. Reconnection with 30s slot hold.",
                    description="Node.js ws WebSocket server. Room/zone management with interest management (only broadcast nearby entities). 20Hz tick loop with delta time. Reconnection with 30s slot hold. Rate limiting per connection. Graceful shutdown with state persistence.",
                    depends_on=["auth_server", "persistence_layer"],
                    output_files=files("world_server", ext, n),
                    platform_layer="backend",
                    priority=2,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
                GameSystemUnit(
                    id="multiplayer_scaffold",
                    title="Multiplayer Scaffold",
                    kind=UnitKind.SERVICE,
                    summary="Shared network protocol scaffold: message envelopes, join/leave handshake, room state snapshots, client RPC stubs.",
                    description="Binds auth_server + world_server + persistence_layer into one reuseable networking scaffold. Defines message envelope schema, join/leave handshake, room state snapshot diffing, and client-side RPC stubs (connect/emit/on). Consumed by every client unit so gameplay code never touches raw sockets.",
                    depends_on=["auth_server", "world_server", "persistence_layer"],
                    output_files=files("multiplayer_scaffold", ext, n),
                    platform_layer="shared",
                    priority=2,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
            ]

            # Large/MMO tier: add matchmaking and chat
            if scale["tier"] >= 3:
                systems += [
                    GameSystemUnit(
                        id="matchmaking",
                        title="Matchmaking Service",
                        kind=UnitKind.SERVICE,
                        summary="Skill-based matchmaking queue. ELO rating, region-aware, party support. Redis-backed queue.",
                        description="Skill-based matchmaking. ELO rating calculation, region-aware server selection, party grouping. Redis-backed queue with 30s timeout. Requeue on disconnect. Returns match room ID and server address.",
                        depends_on=["auth_server", "world_server"],
                        output_files=files("matchmaking", ext, n),
                        platform_layer="backend",
                        priority=3,
                        platform=platform,
                        genre=genre,
                        multiplayer=True,
                    ),
                    GameSystemUnit(
                        id="chat_system",
                        title="Chat System",
                        kind=UnitKind.SERVICE,
                        summary="Zone, party, and global chat channels. Profanity filter. Rate limiting. Message history.",
                        description="Zone, party, and global chat channels over WebSocket. Profanity filter with configurable word list. Rate limiting (5 msg/sec). Message history (last 100 per channel). Mute and report system.",
                        depends_on=["auth_server", "world_server"],
                        output_files=files("chat_system", ext, n),
                        platform_layer="backend",
                        priority=3,
                        platform=platform,
                        genre=genre,
                        multiplayer=True,
                    ),
                ]

        # ── Genre branches ───────────────────────────────────────────────────────

        if genre in ("shooter", "rpg", "survival", "racing", "fighting"):
            systems += [
                GameSystemUnit(
                    id="player_controller",
                    title="Player Controller",
                    kind=UnitKind.SERVICE,
                    summary=f"{p_label} player movement, input handling, animation FSM, camera follow.",
                    description=f"{p_label} player movement, input handling, animation FSM, camera follow. Smooth lerp, coyote time, edge-case handling for diagonal movement and wall clipping. Delta-time normalized. Input buffering for responsive feel.",
                    depends_on=["world_server"] if multiplayer else [],
                    output_files=files("player_controller", ext, n),
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                    multiplayer=multiplayer,
                ),
                GameSystemUnit(
                    id="combat_system",
                    title="Combat System",
                    kind=UnitKind.SERVICE,
                    summary="Weapon firing, projectile physics, hit detection, shield/health. Server-side validation for multiplayer.",
                    description="Weapon firing, projectile physics, hit detection, shield/health management. Server-side hit validation for anti-cheat. Respawn immunity window (2s). Simultaneous-kill resolution. All damage constants externalized.",
                    depends_on=["player_controller"] + (["world_server"] if multiplayer else []),
                    output_files=files("combat_system", ext, n),
                    platform_layer="shared" if multiplayer else "client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                    multiplayer=multiplayer,
                ),
                GameSystemUnit(
                    id="enemy_ai",
                    title="Enemy AI",
                    kind=UnitKind.SERVICE,
                    summary="Patrol, aggro radius, pathfinding, attack patterns, difficulty scaling. Pooled enemies.",
                    description="Patrol state, aggro radius detection, A* pathfinding, attack patterns (melee/ranged), difficulty scaling (multiplier per level). Object-pooled enemies for performance. Boss variants with multiple phases.",
                    depends_on=["player_controller", "combat_system"],
                    output_files=files("enemy_ai", ext, n),
                    platform_layer="client",
                    priority=5,
                    platform=platform,
                    genre=genre,
                ),
            ]
            if scale["tier"] >= 2:
                systems.append(GameSystemUnit(
                    id="inventory_system",
                    title="Inventory System",
                    kind=UnitKind.SERVICE,
                    summary="Item storage, equipment slots, loot drops, item stacking. Persisted to server for multiplayer.",
                    description="Item storage with slot system, equipment slots (weapon/armor/accessory), loot drop tables with rarity weights, item stacking. Server-authoritative for multiplayer. Drag-and-drop UI. Persistence via persistence_layer.",
                    depends_on=["player_controller"] + (["persistence_layer"] if multiplayer else []),
                    output_files=files("inventory_system", ext, n),
                    platform_layer="shared" if multiplayer else "client",
                    priority=6,
                    platform=platform,
                    genre=genre,
                    multiplayer=multiplayer,
                ))

        elif genre == "platformer":
            systems += [
                GameSystemUnit(
                    id="player_controller",
                    title="Player Controller",
                    kind=UnitKind.SERVICE,
                    summary=f"{p_label} platformer movement: run, jump, double-jump, wall-slide, coyote time, animation FSM.",
                    description=f"{p_label} platformer movement: run, jump, double-jump, wall-slide, coyote time (6 frames), jump buffering (8 frames). Animation FSM with 8 states. Smooth lerp on acceleration/deceleration. Edge-case: diagonal movement, wall clipping, slope handling.",
                    depends_on=["world_server"] if multiplayer else [],
                    output_files=files("player_controller", ext, n),
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                    multiplayer=multiplayer,
                ),
                GameSystemUnit(
                    id="level_system",
                    title="Level System",
                    kind=UnitKind.SERVICE,
                    summary="Tilemap loading, collision layers, camera bounds, checkpoint system, level transitions.",
                    description="Tilemap loading from JSON, collision layer parsing, camera bounds per level, checkpoint/respawn system with state save, level transition animations. Supports parallax backgrounds. Level editor export compatibility.",
                    depends_on=["player_controller"],
                    output_files=files("level_system", ext, n),
                    platform_layer="client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="enemy_ai",
                    title="Enemy AI",
                    kind=UnitKind.SERVICE,
                    summary="Patrol, aggro radius, attack patterns. Pooled enemies. Boss variants with multiple phases.",
                    description="Patrol state machine, aggro radius detection, attack patterns (melee/projectile). Object-pooled enemies for performance. Boss variants with 3+ phases, phase transitions on HP thresholds. Drops loot on death.",
                    depends_on=["player_controller", "level_system"],
                    output_files=files("enemy_ai", ext, n),
                    platform_layer="client",
                    priority=5,
                    platform=platform,
                    genre=genre,
                ),
            ]
            if multiplayer:
                systems.append(GameSystemUnit(
                    id="client_network",
                    title="Client Network Layer",
                    kind=UnitKind.SERVICE,
                    summary="WebSocket client. Auto-reconnect with exponential backoff. Message queue during disconnect. Latency display.",
                    description="WebSocket client wrapper. Auto-reconnect with exponential backoff (max 5 retries, cap 30s). Message queue during disconnect (max 100 messages). Latency display (ping/pong). Server message handlers for all game events. Input prediction.",
                    depends_on=["world_server", "player_controller"],
                    output_files=files("client_network", ext, n),
                    platform_layer="client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ))

        elif genre in ("tycoon", "idle", "simulator"):
            systems += [
                GameSystemUnit(
                    id="economy_engine",
                    title="Economy Engine",
                    kind=UnitKind.SERVICE,
                    summary="Producers, consumers, currency, upgrade tree. Tick-based income. Prestige system. Offline earnings.",
                    description="Producers/consumers with configurable rates, currency system, upgrade tree with unlock conditions, tick-based income calculation (1Hz). Prestige/reset system preserving permanent bonuses. Offline earnings catch-up (capped at 8 hours).",
                    depends_on=[],
                    output_files=files("economy_engine", ext, n),
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                ),
                GameSystemUnit(
                    id="ui_system",
                    title="UI System",
                    kind=UnitKind.FRONTEND,
                    summary="HUD, shop panel, upgrade buttons, income display, notification toasts. Responsive layout.",
                    description="HUD with income display (per-second, per-minute), shop panel with upgrade buttons and cost display, notification toasts for milestones, responsive layout for different screen sizes. Animated number transitions. Offline earnings popup on return.",
                    depends_on=["economy_engine"],
                    output_files=files("ui_system", ext, n),
                    platform_layer="client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                ),
            ]

        elif genre in ("space_mmo",) or scale["tier"] >= 4:
            # Full MMO branch
            systems += [
                GameSystemUnit(
                    id="player_controller",
                    title="Player Controller",
                    kind=UnitKind.SERVICE,
                    summary=f"{p_label} ship/character movement, input, camera, physics.",
                    description=f"{p_label} ship/character movement with physics-based flight model. Mouse/keyboard input with configurable bindings. Camera with zoom levels. Collision detection. Delta-time normalized. Input prediction for latency compensation.",
                    depends_on=["world_server"],
                    output_files=files("player_controller", ext, n),
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
                GameSystemUnit(
                    id="combat_system",
                    title="Combat System",
                    kind=UnitKind.SERVICE,
                    summary="Weapon types, projectile physics, hit detection, shield/hull/armor damage model. Server-authoritative.",
                    description="Multiple weapon types (kinetic/energy/explosive), projectile physics with travel time, hit detection with damage type vs shield/armor multipliers, server-authoritative damage calculation. Respawn with 10s immunity. All damage tables in constants.",
                    depends_on=["player_controller", "world_server"],
                    output_files=files("combat_system", ext, n),
                    platform_layer="shared",
                    priority=4,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
                GameSystemUnit(
                    id="economy_engine",
                    title="Economy Engine",
                    kind=UnitKind.SERVICE,
                    summary="Market system, resource harvesting, player-driven trade, price simulation.",
                    description="Player-driven market with buy/sell orders, resource harvesting with yield rates, NPC buy/sell at reference prices to prevent collapse, inflation detection, transaction history. All prices server-authoritative.",
                    depends_on=["persistence_layer", "auth_server"],
                    output_files=files("economy_engine", ext, n),
                    platform_layer="backend",
                    priority=4,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
                GameSystemUnit(
                    id="faction_system",
                    title="Faction System",
                    kind=UnitKind.SERVICE,
                    summary="Nation/guild/squad hierarchy, reputation, diplomacy, territory control.",
                    description="Hierarchical faction system: nation > coalition > community > squad. Reputation tracking per player per faction (-1000 to +1000). Diplomacy states: allied/neutral/hostile. Territory control with contested zones. Faction-gated content.",
                    depends_on=["auth_server", "persistence_layer", "world_server"],
                    output_files=files("faction_system", ext, n),
                    platform_layer="backend",
                    priority=5,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ),
            ]

        else:
            # Generic genre fallback
            systems += [
                GameSystemUnit(
                    id="core_gameplay",
                    title="Core Gameplay",
                    kind=UnitKind.SERVICE,
                    summary=f"Primary game loop, player input, main mechanic for {genre}. Win/lose conditions, scoring.",
                    description=f"Primary game loop, player input handling, main mechanic implementation for {genre}. Win/lose condition detection, scoring system, difficulty progression. Delta-time normalized. Input validation, edge-case handling.",
                    depends_on=["world_server"] if multiplayer else [],
                    output_files=files("core_gameplay", ext, n),
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                    multiplayer=multiplayer,
                ),
                GameSystemUnit(
                    id="ui_system",
                    title="UI System",
                    kind=UnitKind.FRONTEND,
                    summary="HUD, menus, score display, game-over screen. Clean separation from game logic.",
                    description="HUD with live score/health/timer display, main menu, pause menu, game-over screen with high score. Clean separation from game logic via events. Responsive for different resolutions. Accessibility: keyboard navigation.",
                    depends_on=["core_gameplay"],
                    output_files=files("ui_system", ext, n),
                    platform_layer="client",
                    priority=4,
                    platform=platform,
                    genre=genre,
                ),
            ]
            if multiplayer:
                systems.append(GameSystemUnit(
                    id="player_controller",
                    title="Player Controller",
                    kind=UnitKind.SERVICE,
                    summary=f"{p_label} player movement, input, animation. Networked for multiplayer.",
                    description=f"{p_label} player movement, input handling, animation state machine, camera. Networked: sends input to world_server, receives authoritative position. Client-side prediction with server reconciliation.",
                    depends_on=["world_server"],
                    output_files=files("player_controller", ext, n),
                    platform_layer="client",
                    priority=3,
                    platform=platform,
                    genre=genre,
                    multiplayer=True,
                ))

        # ── Cross-genre injections ────────────────────────────────────────────────

        # Economy simulator for genres with complex economies
        if getattr(profile, "has_economy", False) and scale["tier"] >= 2:
            dep = next((s.id for s in systems if s.id in ("economy_engine", "combat_system", "player_controller")), systems[-1].id)
            systems.append(GameSystemUnit(
                id="economy_simulator",
                title="Economy Simulator",
                kind=UnitKind.SERVICE,
                summary="Monte Carlo economy simulation. Validates currency flow, upgrade pricing, inflation curves.",
                description="Monte Carlo economy progression simulation across 1000+ virtual players. Validates currency flow, upgrade pricing, inflation curves. Outputs balance_report.json with flagged outliers.",
                depends_on=[dep],
                output_files=files("economy_simulator", "py", max(n, 3)),
                platform_layer="backend",
                priority=10,
                platform=platform,
                genre=genre,
            ))

        # Balance validator for combat genres
        if genre in ("shooter", "rpg", "survival", "fighting", "moba", "battle_royale", "space_mmo") and scale["tier"] >= 1:
            dep = next((s.id for s in systems if s.id in ("combat_system", "player_controller", "enemy_ai")), systems[-1].id)
            systems.append(GameSystemUnit(
                id="balance_validator",
                title="Balance Validator",
                kind=UnitKind.SERVICE,
                summary="Monte Carlo combat simulation. Detects dominant strategies, TTK outliers, progression pacing issues.",
                description="Monte Carlo combat simulation across all weapon/ability combinations. Detects dominant strategies, TTK outliers, progression pacing issues. Outputs balance_report.json. Run as pre-ship check.",
                depends_on=[dep],
                output_files=files("balance_validator", "py", max(n, 3)),
                platform_layer="backend",
                priority=10,
                platform=platform,
                genre=genre,
            ))

        # Extra user-requested systems
        for extra in extra_systems:
            systems.append(GameSystemUnit(
                id=extra,
                title=extra.replace("_", " ").title(),
                kind=UnitKind.SERVICE,
                summary=f"User-requested: {extra}.",
                description=f"User-requested system: {extra}. Implementation per genre conventions.",
                depends_on=[],
                output_files=files(extra, ext, n),
                platform_layer="shared",
                priority=50,
                platform=platform,
                genre=genre,
            ))

        return systems

    @staticmethod
    def _demote_non_scene_files(systems: list[GameSystemUnit], platform: str, frontend_plan: dict | None) -> list[GameSystemUnit]:
        """A browser-game system that is not a scene must not declare files under a `scenes/` folder.

        The decomposer was told every client system lists "the scene files it implements", so services such as projectile_system
        or enemy_spawner declared `src/scenes/projectile_system.js` and the unit builder wrote a Phaser Scene for them. Its key was
        not in the plan, scene_flow parked the unit, and the build died with "Units never approved" (4 of the first 11 swarm builds).
        A scene file keeps its place only when its name matches a scene key in the plan; any other moves to `systems/<id>/`.
        """
        if not any(t in (platform or "").lower() for t in ("phaser", "javascript", "js", "web", "html")):
            return systems
        keys = {re.sub(r"[^a-z0-9]", "", str((sc or {}).get("key", "")).lower()) for sc in ((frontend_plan or {}).get("scenes") or [])}

        def is_scene_file(path: str) -> bool:
            stem = re.sub(r"[^a-z0-9]", "", path.rsplit("/", 1)[-1].rsplit(".", 1)[0].lower())
            return stem in keys or (stem.endswith("scene") and stem[:-5] in keys)

        for unit in systems:
            if unit.id in ("integration_pass", "design_subagent"):
                continue
            moved = []
            for f in list(getattr(unit, "output_files", None) or []):
                parts = f.split("/")
                if "scenes" in parts[:-1] and not is_scene_file(f):
                    f = f"systems/{unit.id}/{parts[-1]}"
                moved.append(f)
            if moved:
                unit.output_files = list(dict.fromkeys(moved))
                if getattr(unit, "deliverables", None):
                    unit.deliverables = list(unit.output_files)
        return systems

    def _backfill_output_files(
        self,
        systems: list[GameSystemUnit],
        platform: str,
        scale: dict,
    ) -> list[GameSystemUnit]:
        """
        Ensure every unit carries a non-empty, scale-appropriate output_files
        list using the platform's natural extension.

        LLM decomposition frequently returns units with output_files=[] (e.g.
        matchmaking, chat_system, faction_system) — a unit with no declared
        outputs produces an orphaned/failing build and parks at the gate. This
        also normalizes the extension of any hard-coded backend files so a
        Godot build generates .gd, a Phaser build .js, etc.
        """
        ext = _ext(platform)
        n = scale.get("files_per_unit", 3)
        is_js_platform = any(tok in (platform or "").lower() for tok in ("phaser", "javascript", "js"))
        fixed = []
        for unit in systems:
            ofs = list(getattr(unit, "output_files", None) or [])
            if not ofs:
                rel = f"systems/{unit.id}/index.{ext}"
                ofs = [rel]
            # Normalize any suffix that doesn't match the platform extension
            # (handles the old hard-coded ".js" backend files on Godot builds).
            normalized = []
            for p in ofs:
                if "." in p and not p.endswith(f".{ext}"):
                    base = p.rsplit(".", 1)[0]
                    p = f"{base}.{ext}"
                normalized.append(p)
            # CCX runtime-reliability: a Phaser/JS frontend system MUST carry an
            # index.html entrypoint + api.js API client so the merged game can
            # run in a plain browser (no bundler). Without them the tree is not
            # servable and bare ES imports never resolve.
            is_frontend = (
                getattr(unit, "kind", None) == UnitKind.FRONTEND
                or (getattr(unit, "platform_layer", None) or "shared") == "client"
            )
            if is_js_platform and is_frontend:
                for entry in ("index.html", "src/api.js"):
                    if entry not in normalized:
                        normalized.append(entry)
            unit.output_files = normalized
            # Keep estimated_files consistent with the backfilled file list so
            # file-heavy units trigger count-based chunking even when output_files
            # was empty at parse time (LLM-emitted services often omit it).
            if not (getattr(unit, "estimated_files", None) or 0):
                unit.estimated_files = len(normalized)
            fixed.append(unit)
        return fixed

    def _ensure_bookend_units(
        self,
        systems: list[GameSystemUnit],
        platform: str,
        genre: str,
        multiplayer: bool,
    ) -> list[GameSystemUnit]:
        """
        Ensures design_subagent is always first and integration_pass always last.
        Safe to call even if they're already present.
        """
        ext = _ext(platform)
        ids = {s.id for s in systems}

        # The design bookend's deliverables are ALWAYS the four deterministic
        # JSON docs — never LLM-declared code. When the LLM's plan emits its
        # own design_subagent declaring .gd/.js deliverables, the gate's
        # empty-code net demands code files the deterministic builder will
        # never write, regen-looping a unit that was already built correctly.
        _DESIGN_DELIVERABLES = [
            "design/spec.json", "design/palette.json",
            "design/hud_layout.json", "design/asset_prompts.json",
        ]
        _existing_design = next(
            (s for s in systems if s.id == "design_subagent"), None)
        if _existing_design is not None:
            _existing_design.output_files = list(_DESIGN_DELIVERABLES)
            _existing_design.deliverables = list(_DESIGN_DELIVERABLES)
            # The design bookend is built deterministically from the spec
            # alone (UnitBuilder._build_design_subagent) — it must lead the
            # DAG. Keeping the LLM's deps (observed 4d48e4b7: design_subagent
            # <- level/combat/collectibles) put asset_manifest after every
            # gameplay unit; the asset_manifest edges added below then formed
            # cycles that topo_order silently dropped, so gameplay code was
            # generated with no asset catalog and shipped placeholder shapes.
            _existing_design.depends_on = []

        if "design_subagent" not in ids:
            systems.insert(0, GameSystemUnit(
                id="design_subagent",
                title="Design Subagent",
                kind=UnitKind.SERVICE,
                summary="Genre-aware color palette, HUD layout, typography, asset prompts. Consumed by all downstream systems.",
                description="Generates genre-aware color palette, HUD layout, typography guidelines, and asset prompts. Output (design/spec.json) consumed by ALL downstream systems for visual consistency.",
                depends_on=[],
                output_files=["design/spec.json", "design/palette.json", "design/hud_layout.json", "design/asset_prompts.json"],
                estimated_files=6,
                platform_layer="shared",
                priority=0,
                platform=platform,
                genre=genre,
                patch_budget=0,
                verify_after_build=False,
            ))

        if "asset_manifest" not in ids:
            # Derive the game's NEEDED assets from the design's asset prompts and
            # REAL-DOWNLOAD them (ships, weapons, enemies, music) instead of
            # throwing keywords at the router. Runs right after design_subagent —
            # it consumes design/asset_prompts.json — and before any game system
            # so every consumer unit sees the manifest.
            systems.insert(1, GameSystemUnit(
                id="asset_manifest",
                title="Asset Manifest & Download",
                kind=UnitKind.SERVICE,
                summary="Resolve the game's needed assets (models, sprites, sfx, music) into assets/manifest.json with real licensed downloads.",
                description="Derives the concrete asset list from the design subagent's asset prompts (design/asset_prompts.json), routes each through the tiered asset router (Kenney -> OpenGameArt -> itch -> generation fallback), downloads a bounded set of real licensed files, and writes assets/manifest.json. All downstream system units read this manifest to know which actual files they can reference.",
                depends_on=["design_subagent"],
                output_files=["assets/manifest.json", "assets/credits.md"],
                estimated_files=2,
                platform_layer="shared",
                priority=1,
                platform=platform,
                genre=genre,
                patch_budget=0,
                verify_after_build=False,
            ))

        # asset_manifest consumes only design/asset_prompts.json; same reason
        # as above — an LLM-emitted asset_manifest keeps only that edge.
        for s in systems:
            if s.id == "asset_manifest":
                s.depends_on = ["design_subagent"]

        # Visual/client units must see the asset manifest BEFORE generating code,
        # else they emit placeholder shapes while real licensed assets sit unused
        # on disk (the "assets downloaded but never used" defect). Add
        # asset_manifest to the depends_on of frontend/client units so the queue
        # builds it first. Only applies to units on the client layer or with
        # visual deliverables (sprite/scene/texture keywords).
        _am_id = "asset_manifest"
        if _am_id in [s.id for s in systems]:
            _client_kinds = {"frontend"}
            _visual_kw = ("sprite", "texture", "scene", "render", "visual", "player", "obstacle", "collectible", "enemy", "world", "level")
            for s in systems:
                if s.id in (_am_id, "design_subagent", "integration_pass"):
                    continue
                _is_visual = (
                    s.kind in _client_kinds
                    or s.platform_layer == "client"
                    or any(k in (s.id + " " + (s.summary or "")).lower() for k in _visual_kw)
                )
                if _is_visual and _am_id not in (s.depends_on or []):
                    s.depends_on = list(s.depends_on or []) + [_am_id]

        # Entry points are integration_pass's job and MUST be deterministic —
        # for Godot, project.godot + main.gd + Main.tscn are what make the merged
        # folder a runnable project (project-scope completeness grades on them).
        # Leaving them to the LLM let empty builds ship: Mistral emits its own
        # integration_pass whose deliverables are checker scripts (res://integration/
        # *_checker.gd) and empty output_files, so the bookend-injection-only-if-
        # absent path never fired and integration_pass wrote zero entry points
        # (42f680ec, 08d9981d). Force the entry points onto integration_pass's
        # output_files whether the LLM already emitted it or we inject it fresh.
        _plat_low = (platform or "").lower()
        _godot_eps = ["project.godot", "main.gd", "Main.tscn"]
        _entry_points = None
        if any(tok in _plat_low for tok in ("godot", "gdscript")):
            _entry_points = list(_godot_eps)
        elif any(tok in _plat_low for tok in ("phaser", "javascript", "js")):
            _entry_points = ["index.html", "src/api.js"]

        _ip = next((s for s in systems if s.id == "integration_pass"), None) if "integration_pass" in ids else None
        if _ip is not None:
            # Merge the deterministic entry points into the LLM-emitted unit's
            # output_files so it is BOTH a checker AND an entry-point assembler.
            if _entry_points:
                # Preserve the LLM's declared files (checker scripts etc.), which
                # may sit in deliverables and/or output_files.
                _cur = list(getattr(_ip, "output_files", None) or [])
                for d in (getattr(_ip, "deliverables", None) or []):
                    if d and d not in _cur:
                        _cur.append(d)
                for ep in _entry_points:
                    if ep not in _cur:
                        _cur.append(ep)
                _ip.output_files = _cur
        else:
            all_ids = [s.id for s in systems if s.id != "integration_pass"]
            _ofs = (
                ["README.md", "docker-compose.yml", "server/index.js", "server/constants.js", ".env.example"]
                if multiplayer else
                [f"client/src/index.{ext}", f"client/src/constants.{ext}", "README.md", ".env.example"]
            )
            if _entry_points:
                for ep in _entry_points:
                    if ep not in _ofs:
                        _ofs.append(ep)
            systems.append(GameSystemUnit(
                id="integration_pass",
                title="Integration Pass",
                kind=UnitKind.INTEGRATION,
                summary="Wire all systems. Ensure all imports resolve. Entry point. README with setup, env vars, deploy guide.",
                description="Wire all systems together. Ensure all imports resolve. Add entry point. Write README with setup instructions, environment variables, and deploy guide. Generate docker-compose.yml for multiplayer builds.",
                depends_on=all_ids,
                output_files=_ofs,
                estimated_files=6,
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
    if not platform:
        return "js"
    p = platform.lower()
    if any(tok in p for tok in ("godot", "gdscript")):
        return "gd"
    if any(tok in p for tok in ("roblox", "luau", "lua")):
        return "lua"
    if any(tok in p for tok in ("phaser", "javascript", "js")):
        return "js"
    if any(tok in p for tok in ("unity", "csharp", "cs")):
        return "cs"
    if "pygame" in p or p in ("py", "python"):
        return "py"
    return "js"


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
