# GameDecomposer Redesign — Full Specification
**Date:** August 9, 2026
**File:** `conductor/decomposer.py` — `GameDecomposer` class
**Prepared for:** CCX execution tomorrow morning
**Read this entire document before touching any code.**

---

## What the Current Code Actually Does

`GameDecomposer.decompose()` runs one LLM call (`llm_call(prompt, max_tokens=2400)`), tries to parse the response in `_parse()`, and if parsing fails or returns empty, falls back to `_fallback()`.

**The LLM path (`_parse`) has these bugs:**
- `platform=item.get("platform", "godot+gdscript")` — defaults to Godot always. LLM never includes platform in output so every unit gets stamped Godot regardless of what was requested.
- `multiplayer=multiplayer` at line 492 — `multiplayer` is not in scope inside `_parse`. This is a NameError silently swallowed by `except (KeyError, TypeError)`, meaning every LLM-path unit loses its multiplayer flag.
- No validation that required units exist. If LLM skips `auth_server`, the decomposition is accepted as-is.
- No scale awareness. A 2-mechanic game and a space MMO get the same "6-12 systems" instruction.

**The fallback path (`_fallback`) has these bugs:**
- `platformer` genre falls into the `else` branch which only produces `core_gameplay` + `ui_system`. No backend, no player controller, nothing useful for a multiplayer platformer.
- `space_mmo`, `moba`, `battle_royale` have no explicit branches — all fall to `else`.
- Fallback units declare 1-2 output files each. The builder prompt requires 5. Mismatch causes L1 failures immediately.
- No scale awareness. Same unit set for a tiny game and an MMO.

**The prompt has these problems:**
- Max tokens 2400 — tight for complex builds. A 12-unit multiplayer response with full descriptions can exceed this.
- No per-platform file format guidance. LLM doesn't know Phaser uses `.js` in a specific structure vs Godot uses `.gd`.
- Multiplayer backend systems mentioned as "MUST include" with no enforcement mechanism.
- No concept of game scale — unit count is unconstrained.

---

## The Core Addition: Game Scale Classifier

Before decomposition starts, Prosper must classify the game into one of four scale tiers. This drives everything: unit count, file count per unit, max tokens, required systems, prompt constraints.

### Scale Tiers

| Tier | Name | Unit Count | Files Per Unit | Max Tokens | Examples |
|---|---|---|---|---|---|
| 0 | Micro | 3-5 | 3 | 2000 | Pong, Flappy Bird, Snake, coin collector |
| 1 | Small | 5-8 | 5 | 2800 | Galactic Strike, simple platformer, puzzle game |
| 2 | Medium | 8-12 | 5-7 | 3600 | Multiplayer arena, RPG with 3 zones, city builder |
| 3 | Large | 12-18 | 7 | 4800 | Full MMO, open world, 4-service architecture |
| 4 | MMO | 18-25 | 7-10 | 6000 | Celaris, EVE-like, persistent world with economy |

### Scale Classification Rules

The classifier reads the spec and assigns a tier based on these signals:

**Tier 0 (Micro):**
- Single mechanic described in one sentence
- No save state, no progression, no multiplayer
- Single scene/screen
- Examples: "a snake game", "flappy bird clone", "match 3 puzzle"

**Tier 1 (Small):**
- 2-4 distinct mechanics
- Has scoring or simple progression
- Single player OR very simple local multiplayer
- Examples: "space shooter with upgrades", "platformer with 3 levels", "tower defense"

**Tier 2 (Medium):**
- 4-8 distinct systems mentioned in spec
- Online multiplayer OR persistent save state
- Multiple scenes/zones/levels
- Examples: "multiplayer platformer with auth", "RPG with inventory and quests", "city builder with economy"

**Tier 3 (Large):**
- 8+ distinct systems
- Multiple backend services
- Persistent world or large player counts (50+)
- Examples: "MMORPG with guilds", "open world survival", "RTS with multiplayer"

**Tier 4 (MMO):**
- Explicitly MMO/persistent world
- Economy, nations, factions, or massive player counts (500+)
- Multiple distinct services with separate scaling requirements
- Examples: Celaris, EVE-like, anything with "10,000 players" in the spec

### Classifier Implementation

Add this method to `GameDecomposer`:

```python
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

    # Signal detection
    has_economy = any(w in desc_lower for w in ["economy", "market", "trade", "currency", "shop", "buy", "sell"])
    has_factions = any(w in desc_lower for w in ["guild", "faction", "nation", "clan", "alliance"])
    has_open_world = any(w in desc_lower for w in ["open world", "open-world", "sandbox", "procedural", "biome", "chunk"])
    has_persistence = any(w in desc_lower for w in ["save", "persist", "account", "login", "profile", "progress"])
    has_multiple_services = any(w in desc_lower for w in ["microservice", "service", "server", "backend", "database"])
    is_mmo = any(w in desc_lower for w in ["mmo", "massively", "persistent world", "thousands", "10,000", "millions"])
    system_count_hint = sum(1 for w in [
        "combat", "inventory", "economy", "quest", "crafting", "building",
        "trading", "faction", "guild", "world", "auth", "chat", "matchmaking",
        "leaderboard", "achievement", "progression", "physics", "ai", "npc"
    ] if w in desc_lower)

    # MMO tier
    if is_mmo or (max_players >= 500) or (has_factions and has_economy and multiplayer):
        return {
            "tier": 4,
            "name": "mmo",
            "unit_count_min": 18,
            "unit_count_max": 25,
            "files_per_unit": 10,
            "max_tokens": 6000,
        }

    # Large tier
    if (system_count_hint >= 8) or (has_open_world and multiplayer) or (max_players >= 50 and has_economy):
        return {
            "tier": 3,
            "name": "large",
            "unit_count_min": 12,
            "unit_count_max": 18,
            "files_per_unit": 7,
            "max_tokens": 4800,
        }

    # Medium tier
    if (multiplayer and has_persistence) or (system_count_hint >= 4) or (max_players >= 10):
        return {
            "tier": 2,
            "name": "medium",
            "unit_count_min": 8,
            "unit_count_max": 12,
            "files_per_unit": 5,
            "max_tokens": 3600,
        }

    # Small tier
    if (system_count_hint >= 2) or multiplayer or has_persistence or (word_count >= 50):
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
```

---

## All Fixes — Complete List

### Fix 1 — Pass platform/genre/multiplayer through `_parse`

**Current signature:**
```python
def _parse(self, raw: str) -> list[GameSystemUnit]:
```

**New signature:**
```python
def _parse(self, raw: str, platform: str, genre: str, multiplayer: bool) -> list[GameSystemUnit]:
```

**Current bug (line 482):**
```python
platform=item.get("platform", "godot+gdscript"),
```

**Replace with:**
```python
platform=platform,
```

**Current bug (line 483):**
```python
genre=item.get("genre", "shooter"),
```

**Replace with:**
```python
genre=genre,
```

`multiplayer=multiplayer` now works because `multiplayer` is in scope as a parameter.

Update call site in `decompose()`:
```python
systems = self._parse(raw, platform, genre, multiplayer)
```

---

### Fix 2 — Scale-aware `decompose()` entry point

Replace the current `decompose()` method entirely:

```python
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
    Scale-aware: classifies game size first, then constrains decomposition accordingly.
    """
    extra_systems = extra_systems or []

    # Step 1: classify scale
    scale = self._classify_scale(description, genre, multiplayer, max_players)

    # Step 2: get required units for this game
    required = self._required_units(platform, genre, multiplayer, scale["tier"])

    # Step 3: build scale-aware prompt
    prompt = self._build_prompt(
        title, description, platform, genre,
        multiplayer, max_players, extra_systems, scale, required,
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

    # Step 6: ensure design_subagent and integration_pass always present
    systems = self._ensure_bookend_units(systems, platform, genre, multiplayer)

    # Step 7: topological sort
    systems = self._topo_sort(systems)
    return systems
```

---

### Fix 3 — Required units per tier

```python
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
```

---

### Fix 4 — Scale-aware `_build_prompt`

Replace `_build_prompt` entirely:

```python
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
7. Return ONLY a JSON array. No markdown fences, no prose, no explanation.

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
```

---

### Fix 5 — Scale-aware `_fallback`

Replace `_fallback` signature and scale handling:

```python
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
                output_files=files("auth_server", "js", n),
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
                output_files=files("persistence_layer", "js", n),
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
                output_files=files("world_server", "js", n),
                platform_layer="backend",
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
                    output_files=files("matchmaking", "js", n),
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
                    output_files=files("chat_system", "js", n),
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
```

---

### Fix 6 — Bookend units always present

```python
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

    if "design_subagent" not in ids:
        systems.insert(0, GameSystemUnit(
            id="design_subagent",
            title="Design Subagent",
            kind=UnitKind.SERVICE,
            summary="Genre-aware color palette, HUD layout, typography, asset prompts. Consumed by all downstream systems.",
            description="Generates genre-aware color palette, HUD layout, typography guidelines, and asset prompts. Output (design/spec.json) consumed by ALL downstream systems for visual consistency.",
            depends_on=[],
            output_files=["design/spec.json", "design/palette.json", "design/hud_layout.json", "design/asset_prompts.json"],
            platform_layer="shared",
            priority=0,
            platform=platform,
            genre=genre,
            patch_budget=0,
            verify_after_build=False,
        ))

    if "integration_pass" not in ids:
        all_ids = [s.id for s in systems if s.id != "integration_pass"]
        systems.append(GameSystemUnit(
            id="integration_pass",
            title="Integration Pass",
            kind=UnitKind.INTEGRATION,
            summary="Wire all systems. Ensure all imports resolve. Entry point. README with setup, env vars, deploy guide.",
            description="Wire all systems together. Ensure all imports resolve. Add entry point. Write README with setup instructions, environment variables, and deploy guide. Generate docker-compose.yml for multiplayer builds.",
            depends_on=all_ids,
            output_files=(
                ["README.md", "docker-compose.yml", "server/index.js", "server/constants.js", ".env.example"]
                if multiplayer else
                [f"client/src/index.{ext}", f"client/src/constants.{ext}", "README.md", ".env.example"]
            ),
            platform_layer="shared",
            priority=99,
            platform=platform,
            genre=genre,
            patch_budget=0,
            verify_after_build=False,
        ))

    return systems
```

---

### Fix 7 — Markdown stripping in builder (not decomposer)

This is a builder bug but document it here. In `conductor/builder.py`, wherever LLM response is written to files, strip markdown fences first:

```python
def _strip_markdown(content: str) -> str:
    """Strip markdown code fences from LLM output before writing to files."""
    content = content.strip()
    if content.startswith("```"):
        lines = content.splitlines()
        end = len(lines) - 1
        while end > 0 and lines[end].strip() in ("```", ""):
            end -= 1
        content = "\n".join(lines[1:end + 1])
    return content
```

Apply `_strip_markdown()` to every file write in the builder pipeline.

---

## Implementation Order

Execute in this order. Each is independently testable.

**1. Fix 1** — `_parse` signature + platform/genre/multiplayer in scope.
Test: submit Phaser build → all units have `platform="phaser+js"`.

**2. Fix 7** — markdown stripping in builder.
Test: submit any build → no output file contains leading ` ``` ` fences.

**3. Fix 6** — `_ensure_bookend_units`.
Test: `design_subagent` and `integration_pass` present in every build output.

**4. Scale classifier** — `_classify_scale`.
Test: submit descriptions for micro/small/medium/large/mmo games → correct tier assigned each time. Print tier to logs.

**5. Fix 3** — required units per tier.
Test: platformer+multiplayer → `auth_server`, `world_server`, `persistence_layer`, `player_controller`, `level_system`, `enemy_ai` all required.

**6. Fix 4** — scale-aware `_build_prompt`.
Test: micro game prompt has unit_count 3-5, MMO prompt has 18-25.

**7. Fix 5** — scale-aware `_fallback` with full genre branches.
Test: platformer+multiplayer fallback → correct units with correct file counts.

**8. Fix 2** — scale-aware `decompose()` with re-prompt loop.
Test: submit build that produces partial LLM output → re-prompt fires → missing units added.

**Full regression test:** run full test suite. All previously passing tests must still pass.

## Builder Prompt Redesign — Add Alongside Decomposer

File: conductor/builder.py
Find: the method that builds the LLM prompt for each unit (likely _build_prompt or build_prompt)

### Problem
The builder prompt is too vague. It tells the LLM what the unit is but not exactly
what to produce. The LLM infers completeness and gets it wrong — partial files,
missing imports, no Dockerfile, no requirements.txt.

### Fix — Explicit File Checklist in Builder Prompt

The builder prompt must include an explicit checklist of every file the unit
must produce, derived from unit.output_files (which the decomposer now sets correctly).

Replace the vague "build this system" instruction with:

---
You are building the {unit.title} system for {unit.genre} on {unit.platform}.

DESCRIPTION:
{unit.description}

YOU MUST PRODUCE EXACTLY THESE FILES — all of them, complete, no placeholders:
{chr(10).join(f"  - {f}" for f in unit.output_files)}

HARD RULES FOR EVERY FILE:
1. Every file must be complete. No "# TODO", no "pass", no placeholder comments.
2. Every import must resolve. Only import from files listed above or standard library.
3. All numerical values (speeds, damage, costs, timers) go in constants file only. Never hardcode.
4. Every function must have error handling. No bare excepts. Specific exception types.
5. The constants file must contain EVERY tuneable value used anywhere in this unit.
6. Do NOT wrap output in markdown fences. Raw code only.

PLATFORM: {unit.platform}
Platform-specific rules:
- phaser+js: ES6 modules, export default class, Phaser.Scene subclass where applicable
- godot+gdscript: extends Node or appropriate base, @export for tuneable values
- roblox+lua: server/client split enforced, RemoteEvents for cross-boundary calls
- pygame: class-based, pygame.sprite.Sprite subclass where applicable

DEPENDENCIES (these files already exist — import from them freely):
{chr(10).join(f"  - {dep}" for dep in unit.depends_on) or "  - (none)"}

Return ONLY the files, in this exact format and nothing else:

=== FILE: path/to/file.ext ===
<complete file content>

=== FILE: path/to/next.ext ===
<complete file content>
---

### Completeness Check Before L1

Before sending unit output to L1, add a pre-check:

def _check_completeness(unit: GameSystemUnit, produced_files: dict) -> list[str]:
    """
    Check that all expected files were produced before running L1.
    Returns list of missing files.
    Missing files trigger an immediate re-prompt, not an L1 patch attempt.
    This saves patch budget for real L1 failures.
    """
    missing = []
    for expected in unit.output_files:
        if expected not in produced_files or not produced_files[expected].strip():
            missing.append(expected)
    return missing

If missing files found:
- Re-prompt once with: "You forgot to produce these files: {missing}. 
  Return ONLY the missing files in the === FILE: === format."
- If still missing after re-prompt: log as incomplete, park unit, do NOT run L1.
- This preserves the full L1/L2 patch budget for actual code quality fixes.

### Patch Prompt Improvement

When L1 fails and a patch is needed, the patch prompt must include:
1. The FULL content of the failing file (not just the error)
2. The exact compiler/linter error
3. The list of other files in this unit (so imports can be corrected)
4. A reminder of the no-markdown, no-placeholder rules

Current patch prompt likely only sends the error. That's patching blind.

New patch prompt template:
---
The following file failed verification with this error:

ERROR: {error_message}

FULL FILE CONTENT (fix this):
{full_file_content}

OTHER FILES IN THIS UNIT (imports must resolve to these):
{other_files_list}

Return ONLY the corrected file content. No markdown fences. No explanation.
---

### Token Budget Per Unit By Tier

The builder LLM call also needs a scale-aware token budget.
Use unit.patch_budget and scale tier to set max_tokens:

Tier 0 (micro):   max_tokens = 1500 per file
Tier 1 (small):   max_tokens = 2500 per file  
Tier 2 (medium):  max_tokens = 3500 per file
Tier 3 (large):   max_tokens = 5000 per file
Tier 4 (mmo):     max_tokens = 6000 per file

If a unit has 5 files, total token budget = files × per_file_budget.
Call the LLM once per file OR once for all files depending on budget.
Single call for all files is preferred for import consistency.



---

## What This Does Not Fix

- Queue stopping at AWAITING_REVIEW (separate issue)
- `auto_approve=True` bypass (separate CCX task, critical)
- L4 using mocked evidence (separate CCX task, critical)
- Asset router reachability (separate CCX task)

