# Conductor Universal Build Plan — v2
### Prosper builds any game, any size, any genre, any platform

---

## What this document is

A complete implementation plan for making Prosper's Conductor produce ≥80%-complete games across every tier (jam → full MMO), every supported genre (including open world and RTS), and every supported platform (including Roblox). 

Four Claude Code instances — **CC1, CC2, CC3, CC4** — work in **true isolation**. They never wait on each other. Instead, every shared interface is defined in the **Pre-Agreed Contracts** section below, which all four CCs treat as ground truth from day one. Each CC mocks what the others will eventually produce and codes against the agreed shapes.
 
Contract B is now also in effect. CC0 has completed its merge and produced the official GameSystemUnit, GameBuildJob, UnitBuildResult, and register_asset_router definitions. All CCs must read contract-b-stubs.md before writing any code that touches these types. Copy tests/stubs.py from Contract B into your test directory before writing any tests.
---

## Pre-Agreed Interface Contracts
### Read this before touching any code. All CCs code against these shapes exactly.

---

### Contract A — `GameSpecIR` (the canonical intermediate representation)

```python
@dataclass
class GameSpecIR:
    # Core identity
    tier: int                          # 0–4, derived (never a separate classifier call)
    platforms: list[str]               # ["roblox", "godot", "phaser", "pygame", "unity"]
    genres: list[str]                  # ["mmo", "rts", "open_world", "rpg", "tycoon", ...]
    
    # Domain taxonomy
    domains: list[DomainEntry]         # one per active domain from domain_registry/
    
    # Structured data (never summarised — always verbatim from spec)
    numeric_tables: list[NumericTable] # stats, damage tables, unit costs, economy values, etc.
    entities: list[EntityEntry]        # every named entity (enemy type, item, building, NPC, ship class, ...)
    services: list[ServiceEntry]       # populated at tier ≥ 2
    
    # Platform-specific blobs (None if platform not in use)
    roblox: RobloxIR | None
    open_world: OpenWorldIR | None
    rts: RTSIR | None

@dataclass
class DomainEntry:
    name: str           # matches a domain_registry/ filename exactly
    config: dict        # extracted from spec, validated against domain's own schema
    tier_min: int

@dataclass
class NumericTable:
    name: str           # e.g. "enemy_stats", "item_costs", "damage_table", "unit_speeds"
    rows: list[dict]    # verbatim row data — keys are column headers

@dataclass
class EntityEntry:
    id: str             # snake_case stable id, e.g. "goblin_enemy", "health_potion", "frigate", "archer_unit"
    name: str           # display name
    domain: str         # which domain owns this entity
    needs_sprite: bool
    needs_model_3d: bool
    needs_audio: bool
    properties: dict    # everything else from the spec

@dataclass
class ServiceEntry:
    id: str
    name: str
    domains: list[str]  # which domains live in this service

# Platform-specific extensions
@dataclass
class RobloxIR:
    datastores: list[str]         # DataStore keys used
    remote_events: list[str]      # RemoteEvent names
    remote_functions: list[str]   # RemoteFunction names
    game_passes: list[dict]       # {name, price_robux, perks[]}
    dev_products: list[dict]
    services_used: list[str]      # Studio services: ServerScriptService, etc.

@dataclass
class OpenWorldIR:
    map_size_km: float
    chunk_size_m: float
    biomes: list[str]
    poi_types: list[str]          # point-of-interest categories
    procedural: bool
    fast_travel: bool

@dataclass
class RTSIR:
    factions: list[str]
    unit_types: list[str]         # cross-referenced with entities[]
    pathfinding_algo: str         # "astar" | "flowfield"
    fog_of_war: bool
    tech_tree_depth: int
    max_concurrent_units: int
```

---

### Contract B — `Unit` model extension

```python
@dataclass
class Unit:
    # ... existing fields unchanged ...
    domain: str          # matches domain_registry/ filename: "combat", "assets", "rts_ai", etc.
    platform: str        # "roblox" | "godot" | "phaser" | "pygame" | "unity" | "generic"
    unit_kind: UnitKind  # existing enum, unchanged
    
    # New: patch budget override (None = use global formula)
    patch_budget_override: int | None = None
```

---

### Contract C — Asset Manifest (what an asset unit registers in ContractRegistry)

```json
{
  "entity_id": "frigate",
  "sprite_path": "assets/sprites/frigate.png",
  "model_path": "assets/models/frigate.glb",
  "audio_path": "assets/audio/frigate_engine.ogg",
  "roblox_asset_id": "rbxassetid://123456789",
  "thumbnail_path": "assets/thumbnails/frigate_thumb.png"
}
```

---

### Contract D — Domain Registry File Shape (`domain_registry/*.yaml`)

```yaml
name: combat                    # matches filename
description: "..."
depends_on: [entities]          # other domain names
min_tier: 0
platforms: [all]                # or [roblox, godot, ...]
config_schema:                  # JSON Schema for the extracted config
  type: object
  properties:
    damage_types: { type: array }
    # ...
skill_registry_pointer: "combat/melee_v3"
```

---

### Contract E — Patch Loop Budget

```python
def patch_budget(unit: Unit, total_unit_count: int) -> int:
    base = 4
    scale = max(1, total_unit_count // 10)
    budget = base + scale
    if unit.domain == "assets":
        return min(budget, 2)    # asset retries are expensive (API calls)
    if unit.platform == "roblox":
        return min(budget, 6)    # Roblox units need Selene + TestEZ passes
    return min(budget, 12)       # code units: existing cap
```

---

## The Tier Ladder (unchanged)

| Tier | Example | Services | Systems | Files |
|---|---|---|---|---|
| 0 — Jam | Flappy Bird | 1 | 3–6 | 5–15 |
| 1 — Indie SP | Current Conductor sweet spot | 1 | 6–14 | 15–50 |
| 2 — Co-op / MP | World server added | 2 | 14–28 | 50–150 |
| 3 — MMO-lite | Guilds, economy, persistence | 3 | 28–50 | 150–400 |
| 4 — Full MMO | Celaris-class, RTS maps, open worlds | 4+ | 50–100+ | 400–1000+ |

Tiers 0–1 = existing Conductor behavior, byte-identical. Every new feature is additive.

---

## Genre Coverage

| Genre | Tier ceiling | New domains needed | Notes |
|---|---|---|---|
| Platformer, shooter, tycoon | 1–2 | None | Already works |
| Fantasy / Sci-Fi RPG | 2–3 | `ai_npcs`, `dialogue` | Strong coverage |
| Space MMO (Celaris) | 4 | `nations`, `fleet` | Primary stress test |
| Fantasy MMO | 4 | `guilds`, `economy` | Subset of Celaris complexity |
| **Roblox (any genre)** | 0–4 | `roblox_services`, `roblox_monetization` | CC1 + CC2 |
| **Open World** | 3–4 | `open_world_chunks`, `biome_gen`, `poi` | CC4 |
| **RTS** | 2–4 | `rts_units`, `rts_pathfinding`, `rts_fog` | CC2 + CC3 |

---

---

# CC1 — Foundation
## Phases 0, 1, and the Roblox IR Extension

**Model:** Nemotron 3 Ultra  
**Subagents:** Maximum 3 concurrent subagents. Recommended split: one subagent per domain YAML batch (group the 21 domain files into 3 batches of 7), with CC1 itself handling `spec_extractor.py` and schema work directly.  
**Works on:** Schema definition, extraction, domain registry, Roblox IR.  
**Mocks nothing** — CC1 produces the ground truth everything else consumes.  
**Does not touch:** decomposer.py, builder.py, queue.py, game_asset_pipeline.py.

---

### Phase 0 — Regression Guardrail *(first 30 min, before any other work)*

1. Run current Conductor against three specs:
   - A jam-tier spec ("flappy bird clone")
   - A mid RPG spec  
   - Celaris.txt
2. Snapshot the output units, file lists, and any numeric values.
3. Commit as `tests/fixtures/golden/`. **Every later phase must reproduce tier 0–1 outputs byte-identically.**
4. Write a CI script `tests/test_regression.py` that runs the full pipeline against the jam spec and asserts against the golden fixture. This runs after every phase.

---

### Phase 1 — IR Schema + Domain Registry

**`conductor/game_spec_schema.json`**  
JSON Schema for `GameSpecIR` (Contract A). Validate with `jsonschema`. Include `$defs` for `NumericTable`, `EntityEntry`, `ServiceEntry`, `RobloxIR`, `OpenWorldIR`, `RTSIR`.

**`conductor/domain_registry/*.yaml`**  
One file per domain, shape per Contract D. Required domains for v2:

| File | Domain | Min tier | Key config |
|---|---|---|---|
| `combat.yaml` | combat | 0 | damage_types, crit_system, status_effects |
| `economy.yaml` | economy | 1 | currencies, shop_types, transaction_model |
| `inventory.yaml` | inventory | 0 | slot_model, stack_rules, equipment_slots |
| `ai_npcs.yaml` | ai_npcs | 1 | behavior_model, dialogue_system, pathfinding |
| `world_server.yaml` | world_server | 2 | sync_model, tick_rate, max_players |
| `auth_persistence.yaml` | auth_persistence | 2 | auth_method, schema_fields |
| `guilds.yaml` | guilds | 3 | guild_roles, permissions, shared_storage |
| `nations.yaml` | nations | 3 | tech_tree, diplomacy, territory |
| `fleet.yaml` | fleet | 3 | unit_classes, formation_rules, combat_model |
| `roblox_services.yaml` | roblox_services | 0 | datastores, remotes, studio_services |
| `roblox_monetization.yaml` | roblox_monetization | 0 | passes, products, subscription_tiers |
| `roblox_anticheat.yaml` | roblox_anticheat | 1 | checks, thresholds, kick_policy |
| `open_world_chunks.yaml` | open_world_chunks | 3 | chunk_size, stream_radius, lod_levels |
| `biome_gen.yaml` | biome_gen | 3 | biome_list, noise_params, transition_rules |
| `poi.yaml` | poi | 2 | poi_types, density, respawn_rules |
| `rts_units.yaml` | rts_units | 2 | unit_archetypes, formation_model, supply_cap |
| `rts_pathfinding.yaml` | rts_pathfinding | 2 | algorithm, grid_resolution, obstacle_types |
| `rts_fog.yaml` | rts_fog | 2 | fog_model, vision_radius_by_unit |
| `rts_economy.yaml` | rts_economy | 2 | resource_types, gather_rates, building_costs |
| `assets.yaml` | assets | 0 | sprite_style, model_complexity, audio_categories |
| `dialogue.yaml` | dialogue | 1 | tree_model, branch_conditions, voice_acting |
| `intelligence.yaml` | intelligence | 3 | sensor_range, stealth_model, detection_threshold, interdiction_types |
| `fitting.yaml` | fitting | 1 | slot_types, powergrid_model, cpu_model, rarity_tiers, salvage_chance |

**`conductor/spec_extractor.py`**  
The single most important new file. Algorithm:

```
1. Split raw spec into sections (by heading, or by ~500-token chunks if unstructured)
2. For each chunk, run one LLM extraction call:
   "Extract every numeric table, entity definition, named system, and config value 
    from this section into the GameSpecIR schema. Copy numbers verbatim — never summarize."
3. Merge chunk outputs into one GameSpecIR object
4. Validate against game_spec_schema.json — fail loudly on schema violations
5. Derive tier from: domain count, numeric_table count, services[] length, 
   keyword signals ("guild", "persistent world", "thousands of players")
   — no separate classifier call
6. Detect platforms from keywords, file extensions mentioned, or explicit statements
7. If roblox in platforms: run RobloxIR extraction pass (datastores, remotes, passes)
8. If "open world" in genres: run OpenWorldIR extraction pass
9. If "rts" or "real-time strategy" in genres: run RTSIR extraction pass
```

---

### CC1 Test Suite

All tests in `tests/test_cc1.py`.

**T1.1 — Celaris numeric round-trip**  
Run `spec_extractor.py` against Celaris.txt. Assert every numeric value from every table exists verbatim in `ir.numeric_tables`. Zero tolerance — 100% round-trip, not "mostly." Required tables and spot-check values:
- `ship_hp` — Frigate total 8,500; Carrier total 900,000; Mother Ship Hull 2,500,000+
- `ship_damage` — Battleship 60,000–150,000; Carrier 150,000–300,000
- `ship_speed` — Frigate 20 AU/hr warp, x5.0 cap; Mother Ship 2 AU/hr, x1.5 cap
- `ship_evasion` — Frigate 40%, Carrier 5%, Mother Ship 1%
- `battleship_models` — all 5 models (Leviathan/Apocalypse/Iron-Duke/Tsunami/Sentinel) with slot configs and unique traits verbatim
- `carrier_models` — all 5 models (Hive-Mother/Sky-Marshal/Archangel/Void-Reaver/Colossus) with traits verbatim
- `damage_triad` — Kinetic vs Shields 150%, vs Armor 50%; Energy vs Shields 50%, vs Armor 150%; Explosive 100% across all
- `hit_chance` — Railgun base accuracy 85%, Plasma 75%, Missile 65%
- `tech_crate_prices` — Basic 100, Rare 200, Legendary 500, Mystic 1000, Elite 2800
- `population_caps` — Nation 10,000; Coalition 2,000; Community 100; Squad 20; Mother Ship actors 40,000
- `timers` — City surrender 1 hour; Shield duration 1 day; Shield recharge 3 hours; Mother Ship cooldown 2 weeks; Warp spool 5–30s; Cold start 10–20s
- `refinery` — L1 50%, L5 90% efficiency
- `module_rarity` — Common/Uncommon/Green +10%/Rare +25%/Epic +50%/Legendary
- `personal_weapons` — AR-7 12/shot Kinetic; PL-5 18/shot Energy; GL-4 60/shot Explosive AoE; RL-1 150/shot Explosive direct
- `mech_suits` — Basic: +250 Shield +150 Armor; Heavy: +1000 Shield +800 Armor

**T1.2 — Tier derivation accuracy**  
Run extractor against 5 sample specs. Assert tier outputs:
- Flappy Bird clone → tier 0
- Single-player RPG → tier 1  
- Co-op shooter with server → tier 2
- Guild-based MMORPG → tier 3
- Celaris → tier 4

**T1.3 — Domain detection**  
Celaris IR must include: `combat`, `economy`, `nations`, `fleet`, `world_server`, `auth_persistence`, `ai_npcs`, `intelligence`, `fitting`. Assert all present.

**T1.4 — Roblox IR extraction**  
Run against a Roblox tycoon spec. Assert `ir.roblox` is not None. Assert `datastores`, `remote_events`, `game_passes` are populated.

**T1.5 — Open world IR extraction**  
Run against "open world survival RPG" spec. Assert `ir.open_world.chunk_size_m > 0`, `ir.open_world.biomes` is non-empty.

**T1.6 — RTS IR extraction**  
Run against "StarCraft-style RTS" spec. Assert `ir.rts.unit_types` non-empty, `ir.rts.pathfinding_algo` in ["astar", "flowfield"].

**T1.7 — Regression**  
Run full pipeline against jam-tier golden fixture. Assert byte-identical output for tier 0–1 path.

**T1.8 — Schema validation**  
Generate 10 random game descriptions via LLM, run through extractor, assert all pass `game_spec_schema.json` validation without exception.

---

---

# CC2 — Decomposer + RTS Systems
## Phases 2 and 6, plus RTS-specific decomposition

**Model:** Devstral  
**Subagents:** Maximum 3 concurrent subagents. Recommended split: one subagent for `models.py` + `decomposer.py` refactor, one for `service_decomposer.py` + RTS decomposition rules, one for Roblox placement rules + skill registry feedback + test suite.  
**API keys:** 5 NVIDIA keys + 5 Mistral keys available — RPM is not a constraint. Do not throttle or pause generation due to rate limit concerns.

> ⚠️ **DEVSTRAL PERSISTENCE DIRECTIVE — NON-NEGOTIABLE**
> This instance runs on Devstral. Devstral must not stop, pause, declare completion early, or report that it has "spent too much time" at any point before every item in this CC's scope is fully implemented and every test in `tests/test_cc2.py` passes. Time spent is not a valid reason to stop. If a file is partially written, finish it. If a test is failing, fix it. If a subagent returns incomplete work, pick it up and complete it. This work is not done until `pytest tests/test_cc2.py` exits 0 with all tests passing. Do not hand off to Gate unless a specific test has failed its full patch budget — not because work is taking long.

**Works on:** decomposer.py, models.py, service_decomposer.py, RTS domain logic.  
**Mocks:** `GameSpecIR` — uses the schema from Contract A but generates test fixtures by hand or with a simple fixture builder. Does NOT wait for CC1's extractor.  
**Does not touch:** builder.py, queue.py, game_asset_pipeline.py, integrator.py.

---

### Phase 2 — Decouple Decomposer from SaaS Assumptions

**`conductor/models.py`**  
Add `domain: str` and `platform: str` to `Unit` per Contract B. Default both to `"generic"` so existing code is unaffected.

**`conductor/decomposer.py`**  
- Gate `_inject_security_unit` behind: `spec_ir.domains` containing `"world_server"` or `"auth_persistence"`. Single-player Phaser and Godot builds must never receive JWT/RBAC middleware units.
- Replace raw-description `_PROMPT` with domain-aware variant. Feed `ir.domains[]` + `ir.numeric_tables[]` directly — not raw prose. At tier 2+ this becomes one decomposition call per service, not one for the whole game.
- Set `unit.domain` from `domain_registry` match during decomposition.
- Set `unit.platform` from `ir.platforms[0]` (primary platform).

**`conductor/service_decomposer.py`** *(new)*  
```
if ir.tier < 2:
    return [single_service_wrapping_all_domains(ir)]
    
# tier 2+: split by ir.services[]
services = []
for svc in ir.services:
    service_ir = filter_ir_to_service(ir, svc)
    systems = system_decomposer.decompose(service_ir)  # existing logic
    services.append(Service(id=svc.id, systems=systems))
return services
```

**Roblox decomposition rules** (activated when `unit.platform == "roblox"`):
- Every script unit must be tagged with its Studio service: `ServerScriptService`, `ReplicatedStorage`, `StarterGui`, `ServerStorage`, `StarterPlayerScripts`.
- DataStore units always go in `ServerScriptService` — never replicated.
- RemoteEvent/RemoteFunction units go in `ReplicatedStorage`.
- Anti-cheat units go in `ServerScriptService` only (never `StarterPlayerScripts`).
- `_inject_security_unit` for Roblox produces a Luau anti-cheat unit using `roblox_anticheat` domain config, not JWT middleware.

**RTS decomposition rules** (activated when `"rts"` in `ir.genres`):
- Decompose into these mandatory RTS units (in dependency order):
  1. `grid_system` — map grid, obstacle map, terrain types
  2. `pathfinding_system` — A* or flow-field per `ir.rts.pathfinding_algo`
  3. `unit_registry` — stat definitions for all unit types in `ir.rts.unit_types`
  4. `unit_controller` — move, attack, formation, supply cap enforcement
  5. `fog_of_war_system` — if `ir.rts.fog_of_war`
  6. `resource_system` — gather rates, storage, per `rts_economy` domain config
  7. `building_system` — construction, tech unlocks
  8. `tech_tree` — depth per `ir.rts.tech_tree_depth`
  9. `ai_opponent` — if single-player, uses behavior tree; if multiplayer, exposes same interface for human players
  10. `hud_system` — minimap, unit selection box, command panel

---

### Phase 6 — Skill Registry Feedback

After any build completes:
```python
def feedback_to_skill_registry(build_result: BuildResult, ir: GameSpecIR):
    for unit in build_result.units:
        score = compute_unit_score(unit)   # pass/fail/partial
        key = (ir.tier, unit.domain, unit.platform)
        skill_registry.update(key, unit.decomposition_pattern, score)
        # Partial successes count — a unit that passes static checks but 
        # fails integration still informs future decomposition.
```

Key: `(tier, domain, platform)` — so a Roblox combat unit at tier 2 doesn't pollute the pattern for a Godot combat unit at tier 1.

---

### CC2 Test Suite

All tests in `tests/test_cc2.py`. Uses hand-crafted `GameSpecIR` fixtures matching Contract A shape — does not depend on CC1 running.

**T2.1 — No JWT injection on single-player Godot**  
Build a tier-1 Godot RPG fixture IR (`platforms=["godot"]`, no `world_server` domain). Assert zero units have `domain == "auth_persistence"` and zero files reference `jwt`, `rbac`, or `middleware`.

**T2.2 — JWT injection fires correctly on multiplayer**  
Build a tier-2 IR with `world_server` domain. Assert exactly one unit with `domain == "auth_persistence"` is emitted.

**T2.3 — Roblox unit service tagging**  
Build a Roblox tycoon fixture IR. Assert every unit has a `studio_service` tag. Assert DataStore unit is in `ServerScriptService`. Assert RemoteEvent unit is in `ReplicatedStorage`.

**T2.4 — Roblox anti-cheat is Luau, not JWT**  
Build a Roblox multiplayer IR with `roblox_anticheat` domain. Assert the injected security unit generates Luau heartbeat detection, not JWT middleware.

**T2.5 — RTS mandatory unit set**  
Build an RTS fixture IR with `fog_of_war=True`, `pathfinding_algo="flowfield"`. Assert all 10 mandatory RTS units are present in decomposition output. Assert `pathfinding_system` unit has `flowfield` in its description, not `astar`.

**T2.6 — RTS unit dependency order**  
Assert `unit_controller` has `depends_on` containing `grid_system` and `unit_registry`. Assert `tech_tree` has `depends_on` containing `resource_system`.

**T2.7 — Service split at tier 2+**  
Build a tier-3 IR with 3 services. Assert `service_decomposer` returns exactly 3 service objects. Assert each system is assigned to exactly one service.

**T2.8 — Service split no-op at tier 0–1**  
Build a tier-1 IR. Assert `service_decomposer` returns exactly 1 service containing all systems. Assert output is identical to calling `system_decomposer` directly.

**T2.9 — Open world domain decomposition**  
Build an open world IR. Assert units include `chunk_loader`, `biome_generator`, `poi_spawner`, `lod_controller`. Assert `chunk_loader` has `depends_on` containing `biome_generator`.

**T2.10 — Regression**  
Run decomposer against tier-0 jam fixture. Assert output unit list is byte-identical to Phase 0 golden snapshot.

---

---

# CC3 — Contract Layer + Patch Loop
## Phases 3 and 4, plus Roblox verification pipeline

**Model:** Devstral  
**Subagents:** Maximum 3 concurrent subagents. Recommended split: one subagent for `builder.py` + `contract_extractor.py`, one for the full Roblox verifier pipeline + `l3_cross_service.py`, one for `l4_open_world.py` + `l4_rts.py` + test suite (T3.1–T3.23).  
**API keys:** 5 NVIDIA keys + 5 Mistral keys available — RPM is not a constraint. Do not throttle or pause generation due to rate limit concerns.

> ⚠️ **DEVSTRAL PERSISTENCE DIRECTIVE — NON-NEGOTIABLE**
> This instance runs on Devstral. Devstral must not stop, pause, declare completion early, or report that it has "spent too much time" at any point before every item in this CC's scope is fully implemented and every test in `tests/test_cc3.py` passes. Time spent is not a valid reason to stop. If a file is partially written, finish it. If a test is failing, fix it. If a subagent returns incomplete work, pick it up and complete it. The L4 genre scripts (`l4_open_world.py`, `l4_rts.py`) and the cross-service verifier (`l3_cross_service.py`) are not optional — they are in scope and must be fully implemented. This work is not done until `pytest tests/test_cc3.py` exits 0 with all 23 tests passing. Do not hand off to Gate unless a specific test has failed its full patch budget — not because work is taking long.

**Works on:** builder.py, queue.py, contract_extractor.py, Roblox verifier integration.  
**Mocks:** Uses stub `ContractRegistry` (already exists), stub `Unit` objects with `domain` and `platform` fields per Contract B. Does NOT wait for CC2.  
**Does not touch:** decomposer.py, game_asset_pipeline.py, integrator.py.

---

### Phase 3 — Context Threshold + Contract Wiring

**`conductor/builder.py` — `_BUILD_PROMPT` assembly**

```python
FILE_COUNT_THRESHOLD = 50  # roughly tier 1/2 boundary

def build_prompt(unit, registry, all_units):
    if len(all_units) <= FILE_COUNT_THRESHOLD:
        # Current behavior: inject full sibling source
        context = inject_full_sibling_source(unit, all_units)
    else:
        # Above threshold: contracts only
        context = registry.bundle_for_unit(unit)
    
    # Roblox: always append Rojo structure hint + Selene-clean examples
    if unit.platform == "roblox":
        context += roblox_context_block(unit)
    
    return assemble_prompt(unit, context)
```

**`conductor/contract_extractor.py`** *(new)*  
After a unit is approved, extract its public interface. No LLM creativity — mechanical parse:

```python
def extract_contract(unit: Unit, source_files: dict) -> UnitContract:
    contract = UnitContract(unit_id=unit.id, domain=unit.domain)
    
    for path, source in source_files.items():
        if unit.platform == "roblox":
            contract.remote_events += extract_luau_remotes(source)
            contract.datastore_keys += extract_datastore_keys(source)
            contract.module_exports += extract_luau_exports(source)
        elif path.endswith(".py"):
            contract.functions += extract_python_signatures(source)
            contract.endpoints += extract_fastapi_routes(source)
            contract.db_schema += extract_sqlalchemy_tables(source)
        elif path.endswith(".js") or path.endswith(".ts"):
            contract.functions += extract_js_exports(source)
            contract.endpoints += extract_express_routes(source)
        
        # Asset manifest variant (for asset units from CC4)
        if unit.domain == "assets":
            contract.asset_manifest = extract_asset_manifest(source)
    
    registry.write(unit.id, contract)
    return contract
```

**Open world contract specifics:**  
For units with `domain == "open_world_chunks"`, extract chunk interface:
```python
contract.chunk_interface = {
    "load_fn": "load_chunk(x, z) -> ChunkData",
    "unload_fn": "unload_chunk(x, z)",
    "chunk_size_m": ir.open_world.chunk_size_m
}
```

---

### Phase 4 — Per-Unit Patch Loop

Conductor currently has **zero** automated retry. This phase builds it.

**`conductor/queue.py` / `conductor/builder.py` — per-unit loop**

```python
def build_unit_with_retry(unit: Unit, total_units: int, ir: GameSpecIR) -> UnitResult:
    budget = patch_budget(unit, total_units)  # Contract E formula
    
    for attempt in range(budget):
        result = builder.build(unit)
        
        errors = run_verifiers(unit, result)
        
        if not errors:
            contract_extractor.extract_contract(unit, result.files)
            return UnitResult.success(result)
        
        if attempt < budget - 1:
            # Feed errors back — include verifier output + prior attempt diff
            unit = unit.with_error_context(errors, attempt)
        
    # Budget exhausted — hand to Gate (human review), not failure
    return UnitResult.gate_needed(result, errors)
```

**Verifier stack (L1–L4):**

The pipeline runs four verification levels in sequence. A unit must clear every applicable level before its patch budget is considered exhausted.

| Level | What it does |
|---|---|
| **L1 — Static** | Linting, type enforcement, Selene (Roblox), GDScript type hints, import resolution, deprecated API scan |
| **L2 — Test runner** | Install deps, execute pytest / npm test / TestEZ; assert exit 0 |
| **L3 — Runtime probe** | Spawn the server/service, probe HTTP endpoints, assert /health responds correctly. At tier 2+: boot the full multi-service stack and run cross-service integration checks (see below). |
| **L4 — Autonomous play-test** | WebSocket-driven test runner presses real inputs, waits frames, takes screenshots, and asserts node properties inside the live engine; Gemini Vision scores the HTML5 export |

---

### L3 Cross-Service Integration (tier 2+, all game types)

Every game with 2+ services must pass these checks before the build is considered complete. These run as the final stage of L3, after per-service `/health` probes pass. They apply to **every genre** — platformer, shooter, RPG, RTS, open world, MMO — any time the game has been decomposed into multiple services.

**`conductor/verifier/l3_cross_service.py`** *(new)*

```python
def run_cross_service_checks(ir: GameSpecIR, compose_path: str) -> list[VerifierError]:
    if len(ir.services) < 2:
        return []   # single-service games skip entirely
    
    errors = []
    
    # 1. Boot the full stack
    errors += boot_stack(compose_path)          # docker compose up -d, wait for all /health
    
    # 2. Health mesh — every service reachable from every other
    errors += check_health_mesh(ir.services)
    
    # 3. Cross-service request — fire one real call across each service boundary
    errors += check_service_boundaries(ir.services, contracts)
    
    # 4. Auth propagation — JWT issued by auth service accepted by all others
    errors += check_auth_propagation(ir.services)
    
    # 5. Shared state consistency — write via service A, read via service B
    errors += check_shared_state(ir.services)
    
    # 6. Graceful degradation — kill one non-critical service, assert others return 503 not 500
    errors += check_graceful_degradation(ir.services)
    
    # Always tear down
    teardown_stack(compose_path)
    
    return errors
```

**Check definitions:**

**`boot_stack`** — runs `docker compose up -d`, polls every service's `/health` endpoint at 1s intervals, fails after 60s if any service hasn't responded. Captures container logs on failure and attaches them to the `VerifierError` for the patch loop to consume.

**`check_health_mesh`** — from inside each container, curls every other container's `/health` via the internal Docker network name (not localhost). Catches misconfigured hostnames, missing env vars, and network policy errors that only show at runtime.

**`check_service_boundaries`** — for each `external_dependency` declared in the IR, fires one real HTTP request across the boundary and asserts a 2xx response. Uses the ContractRegistry to know the correct endpoint, method, and a minimal valid payload for each call. Genre-specific examples:
- MMO/co-op: `fleet_service → auth_service GET /api/validate-token`
- RTS: `ai_opponent_service → unit_registry_service GET /api/units`
- Open world: `chunk_service → poi_service GET /api/pois?chunk_x=0&chunk_z=0`
- Tycoon/RPG: `economy_service → persistence_service POST /api/save`

**`check_auth_propagation`** — requests a JWT from the auth service. Replays it as a Bearer token against every other service's first protected endpoint. Asserts all return 2xx, not 401/403. Confirms the signing secret is correctly shared across containers via env var.

**`check_shared_state`** — writes a test record through service A's write endpoint. Reads it back through service B's read endpoint. Asserts the value round-trips correctly. For Roblox multi-place: uses `MemoryStoreService` as the shared bus instead of HTTP.

**`check_graceful_degradation`** — stops one non-critical service (determined by dependency graph — never the auth or persistence service). Fires requests to its dependents. Asserts they return structured error responses (HTTP 503 with a JSON body), not unhandled exceptions or container crashes.

**Roblox multi-place variant:**

Roblox has no docker-compose, so L3 cross-service runs differently:

```python
def run_roblox_cross_place_checks(ir: GameSpecIR) -> list[VerifierError]:
    # 1. Assert MessagingService calls use correct topic names (from ContractRegistry)
    errors += check_messaging_topics(ir.roblox.remote_events, contracts)
    
    # 2. Assert TeleportService calls reference valid PlaceIds from rojo.json
    errors += check_teleport_place_ids(ir.roblox, rojo_manifest)
    
    # 3. Assert MemoryStoreService keys don't collide across places
    errors += check_memory_store_key_namespacing(ir.roblox)
    
    return errors
```

**When cross-service L3 triggers patch loop:**

If any cross-service check fails, the error is attributed to the specific unit that owns the broken boundary (the client-side unit that made the bad call, or the server-side unit that responded incorrectly). That unit re-enters the patch loop with the full error context — container logs, the failing request/response, and the contract it was supposed to conform to.

**New tests for CC3 test suite:**

**T3.18 — Cross-service check skips for single-service games**
Build a tier-1 IR with 1 service. Assert `run_cross_service_checks` returns immediately with zero errors and does not attempt to boot any stack.

**T3.19 — Health mesh catches misconfigured hostname**
Stub `boot_stack` to succeed. Inject a service with a wrong internal hostname. Assert `check_health_mesh` returns a `VerifierError` naming the unreachable service.

**T3.20 — Auth propagation failure triggers correct unit patch**
Stub auth service to issue a JWT signed with key A. Stub service B to validate with key B (mismatch). Assert the error is attributed to service B's auth middleware unit, not service A.

**T3.21 — Shared state round-trip passes on correct implementation**
Stub service A write → Redis → service B read with matching keys. Assert `check_shared_state` returns zero errors.

**T3.22 — Graceful degradation: 503 not 500**
Stub a killed service. Assert dependent returns a response parseable as `{"error": ..., "status": 503}`. Assert `check_graceful_degradation` fails if the dependent returns a raw Python exception trace.

**T3.23 — Roblox: MessagingService topic name collision**
Build a Roblox multi-place IR where two places use the same topic name for different event types. Assert `check_messaging_topics` returns a collision error.

---

**L4 genre scripts — current coverage and gaps:**

L4 currently ships genre scripts for: **platformer, shooter, RPG, racer**. Two genres used by this plan are not yet covered:

| Genre | Status | Script needed |
|---|---|---|
| Platformer | ✅ Exists | — |
| Shooter | ✅ Exists | — |
| RPG | ✅ Exists | — |
| Racer | ✅ Exists | — |
| **Open World** | ❌ Missing | `l4_open_world.py` — walk player across chunk boundary, assert chunk load/unload fires; discover one POI per `ir.open_world.poi_types`; traverse two biome transitions; assert no frame-rate drop below threshold during streaming |
| **RTS** | ❌ Missing | `l4_rts.py` — box-select a unit group, issue move command, assert pathfinding reaches destination; attack an enemy unit; queue a resource gather cycle; construct one building; assert tech unlock fires after prerequisite is met |

**CC3 deliverable:** Both `l4_open_world.py` and `l4_rts.py` must be written and wired into the verifier dispatch table as part of Phase 3/4 work. They live alongside the existing genre scripts and are activated when `"open_world"` or `"rts"` appears in `ir.genres`.

**Verifiers run per `unit.platform`:**

| Platform | L1–L3 checks | L4 |
|---|---|---|
| `roblox` | Selene lint, Rojo structure validation, deprecated API scan (`loadstring`, `HttpService` unguarded, raw-ID `require`), TestEZ test suite execution, anti-cheat pattern check | ⚠️ No live input driver equivalent to Godot L4 — TestEZ covers unit logic but not real input/frame playback. Live input driver for Roblox is a **future gap** (not in scope for this plan). |
| `godot` | GDScript type hints present, `--check-only` headless build (if binary available), static migration scan (`yield()`, old-style `.connect()`) | L4 WebSocket runner + Gemini Vision HTML5 scoring; genre scripts per table above |
| `phaser` / `pygame` | pytest / npm test, import resolution check | L4 not applicable (no live engine session) |
| `generic` | Static analysis, import resolution, contract conformance | L4 not applicable |

**RTS-specific verifiers:**
- `rts_pathfinding` unit: assert path found in test grid with known obstacles (deterministic check)
- `rts_units` unit: assert all unit types in `ir.rts.unit_types` have stat entries in generated registry
- `fog_of_war_system`: assert reveal/hide cycle produces correct visibility matrix on 10×10 test grid

**Open world-specific verifiers:**
- `chunk_loader`: assert load/unload cycle produces no memory leak (reference count check)
- `biome_generator`: assert every biome in `ir.open_world.biomes` can be generated without exception
- `poi_spawner`: assert POI density stays within configured bounds on a 5×5 chunk test grid

---

### Roblox Verification Pipeline (Phase 3 addition)

```python
def verify_roblox_unit(unit: Unit, files: dict) -> list[VerifierError]:
    errors = []
    
    for path, source in files.items():
        # 1. Selene lint (or deprecated-API fallback scanner)
        errors += run_selene(source) or run_deprecated_api_scanner(source)
        
        # 2. Rojo project structure check
        errors += check_rojo_placement(path, unit.studio_service)
        
        # 3. Security antipatterns
        if "loadstring" in source:
            errors.append(VerifierError("loadstring usage detected — security risk"))
        if "require(" in source and not uses_module_id_variable(source):
            errors.append(VerifierError("raw-ID require detected"))
        if "HttpService" in source and not has_pcall_wrapper(source):
            errors.append(VerifierError("unguarded HttpService call"))
        
        # 4. DataStore in client scripts
        if unit.studio_service != "ServerScriptService" and "DataStore" in source:
            errors.append(VerifierError("DataStore called from non-server context"))
        
        # 5. RemoteEvent on wrong side
        if unit.studio_service == "ServerScriptService" and "FireServer" in source:
            errors.append(VerifierError("FireServer called from server — use FireClient/FireAllClients"))
    
    # 6. Auto-generate TestEZ suite and run
    test_suite = generate_testez_suite(unit)
    errors += run_testez(test_suite, files)
    
    return errors
```

---

### CC3 Test Suite

All tests in `tests/test_cc3.py`. Uses stub `Unit` objects (Contract B shape) and a stub `ContractRegistry`. Does NOT depend on CC1 or CC2 running.

**T3.1 — Full source injection below threshold**  
Build with 30 units. Assert `_BUILD_PROMPT` contains sibling source code, not just contract signatures.

**T3.2 — Contract-only injection above threshold**  
Build with 60 units. Assert `_BUILD_PROMPT` contains only contract signatures from `ContractRegistry.bundle_for_unit()`. Assert no full source code present.

**T3.3 — Contract extraction — Python endpoints**  
Run `contract_extractor` on a FastAPI file with 3 routes. Assert contract has exactly 3 entries in `endpoints`, with correct method/path/return type.

**T3.4 — Contract extraction — Roblox**  
Run `contract_extractor` on a Luau ModuleScript. Assert `module_exports` populated. Assert `remote_events` list matches `BindableEvent` declarations.

**T3.5 — Contract extraction — asset manifest**  
Run `contract_extractor` on an asset unit with `domain="assets"`. Assert `asset_manifest` has `entity_id`, `sprite_path`, and at least one of `model_path`/`audio_path`.

**T3.6 — Patch loop terminates on success**  
Mock verifier to return no errors on attempt 2. Assert loop exits after attempt 2, not after full budget.

**T3.7 — Patch loop hands to Gate on budget exhaustion**  
Mock verifier to always return errors. Assert result is `UnitResult.gate_needed`, not an exception. Assert error context is attached.

**T3.8 — Asset unit gets small budget**  
Asset unit (domain="assets") with 100 total units. Assert `patch_budget` returns ≤ 2.

**T3.9 — Roblox unit gets capped budget**  
Roblox unit with 100 total units. Assert `patch_budget` returns ≤ 6.

**T3.10 — Selene: loadstring rejection**  
Pass a Luau file containing `loadstring(...)`. Assert `verify_roblox_unit` returns an error mentioning "loadstring".

**T3.11 — Selene: DataStore in client context**  
Pass a Luau file in `StarterPlayerScripts` service that calls `:GetAsync()`. Assert DataStore-in-client error is raised.

**T3.12 — Selene: clean file passes**  
Pass a well-formed Luau ModuleScript with no antipatterns. Assert zero verifier errors.

**T3.13 — RTS pathfinding verifier**  
Generate a `rts_pathfinding` unit stub. Assert verifier runs grid test and fails on a known unsolvable map. Assert verifier passes on a known solvable map.

**T3.14 — Open world chunk verifier**  
Generate a `chunk_loader` stub that leaks a reference. Assert verifier reports memory issue. Generate a clean implementation. Assert verifier passes.

**T3.15 — Regression**  
Run full builder pipeline against tier-0 jam fixture. Assert output identical to golden snapshot.

**T3.16 — L4 open world script registered and dispatchable**  
Assert `l4_open_world.py` exists and is registered in the verifier dispatch table. Build an open world IR fixture. Assert `run_verifiers` selects `l4_open_world` as the L4 script (not a platformer/shooter script). Assert the script's declared assertions cover: chunk boundary crossing, POI discovery for each type in `ir.open_world.poi_types`, and at least two biome transitions.

**T3.17 — L4 RTS script registered and dispatchable**  
Assert `l4_rts.py` exists and is registered in the verifier dispatch table. Build an RTS IR fixture with `fog_of_war=True`. Assert `run_verifiers` selects `l4_rts` as the L4 script. Assert the script's declared input sequence covers: unit box-select, move command, attack command, resource gather, building construction, and tech unlock assertion.

---

---

# CC4 — Asset Pipeline + Open World + Multi-Service Merge
## Phases 1.5, 5, and open world generation

**Model:** Nemotron 3 Ultra  
**Subagents:** Maximum 3 concurrent subagents. Recommended split: one subagent for `asset_decomposer.py` + `game_asset_pipeline.py` rewrites, one for `open_world_generator.py`, one for `integrator.py` multi-service merge + docker-compose generation + Roblox multi-place merge.  
**Works on:** game_asset_pipeline.py, asset_decomposer.py, integrator.py, open world generation.  
**Mocks:** Uses stub `GameSpecIR` fixtures (Contract A shape). Uses stub `ContractRegistry` for asset manifests. Does NOT wait for CC1, CC2, or CC3.  
**Does not touch:** decomposer.py, builder.py, queue.py.

---

### Phase 1.5 — Asset Pipeline Integration

**The gap today:** `core/game_asset_pipeline.py` is never called from `conductor/`. A Conductor build generates code that references sprites that were never created. Additionally, the pipeline is genre-keyed (fixed prompts per genre string), not entity-driven.

**`conductor/asset_decomposer.py`** *(new)*  
For each entity in `ir.entities` that needs a visual/audio representation, emit an asset unit into the build DAG:

```python
def decompose_assets(ir: GameSpecIR) -> list[Unit]:
    units = []
    for entity in ir.entities:
        if not (entity.needs_sprite or entity.needs_model_3d or entity.needs_audio):
            continue
        
        unit = Unit(
            id=f"asset_{entity.id}",
            domain="assets",
            platform=ir.platforms[0],
            depends_on=[],           # asset units rarely depend on each other
            contracts_out=[entity.id],
            patch_budget_override=2  # small budget per Contract E
        )
        
        # Roblox: add roblox_asset_id to contract output shape
        if ir.platforms[0] == "roblox":
            unit.extra["upload_via_open_cloud"] = True
        
        units.append(unit)
    
    return units

# Asset units go into the DAG BEFORE code units start.
# Code units that reference entity assets must depend_on their asset unit.
```

**`core/game_asset_pipeline.py` — key rewrites**

*`_get_sprite_prompts(entities, genre_hint, platform)`*  
Replace the fixed genre-string lookup with entity-driven generation:
```python
# Before: branches on a fixed genre string → same 6 prompts for all "shooter" games
# After: one prompt per entity, genre is a style modifier, not the source of what's generated

for entity in entities:
    base_desc = entity.properties.get("visual_description", entity.name)
    style = f"in a {genre_hint} art style" if genre_hint else ""
    prompt = f"{base_desc} game sprite {style}, top-down view, transparent background"
    prompts.append((entity.id, prompt))
```

*`_get_model_prompts(entities, genre_hint)`*  
Same pattern — one 3D model prompt per entity with a Sloyd.ai-compatible description derived from entity properties, not a fixed genre list.

*`upload_to_roblox(asset_manifest)`*  
After sprite/model generation, upload via Open Cloud API. Register returned `rbxassetid://` in asset manifest. This path already exists — just needs to be called from Conductor, not only from `/game/build`.

**Wiring into Conductor flow:**

```
spec_extractor (CC1) → asset_decomposer → [asset units in DAG]
                    ↘ service_decomposer (CC2) → [code units in DAG]

Build queue runs asset units first (parallelized).
Code units that depend on entity assets block until their asset unit's contract is registered.
```

**Celaris entity asset breakdown (reference for fixture tests only):**

> ⚠️ **This table is a Celaris-specific example, not a template.** The asset pipeline must derive entity lists entirely from `ir.entities` for every game. A platformer with 3 enemy types produces 3 asset units. A tycoon with 8 building types produces 8. The pipeline must never assume ships, characters, or any Celaris-specific entity type. The table below exists only so CC4's fixture tests have concrete expected values to assert against.

Celaris is the stress-test for the asset pipeline. The full entity list extracted from Celaris.txt produces the following asset units — all parallelizable:

| Entity group | Count | Asset types needed |
|---|---|---|
| Ship classes (Frigate/Destroyer/Cruiser/Battleship/Carrier/Mother Ship) | 6 | Sprite (top-down), 3D model, engine SFX |
| Battleship named models (Leviathan/Apocalypse/Iron-Duke/Tsunami/Sentinel) | 5 | Sprite variant, 3D model |
| Carrier named models (Hive-Mother/Sky-Marshal/Archangel/Void-Reaver/Colossus) | 5 | Sprite variant, 3D model |
| Player characters | 30 | Sprite sheet (idle/run/shoot), portrait |
| Mech suits (Basic/Rare/Legendary) | 3 | Sprite, 3D model |
| Personal weapons (AR-7/PL-5/GL-4/RL-1) | 4 | Sprite, SFX |
| **Total** | **53+** | |

Asset units for named ship models inherit their base class 3D model as a starting context — the prompt should reference the base class and describe the model's unique trait (e.g. "Leviathan dreadnought variant of the Battleship, +15% hull mass, heavier hull plating"). This prevents 53 completely independent generation calls producing stylistically inconsistent ships.

### Open World Generation Systems

**`conductor/open_world_generator.py`** *(new)*  
Activated when `ir.open_world is not None`. Generates the following unit tree:

```
biome_generator          ← noise params from ir.open_world
    └── chunk_data_model ← defines ChunkData shape (contract output)
        └── chunk_loader ← streams/unloads chunks, LOD levels from ir.open_world.lod_levels
            └── poi_spawner  ← spawns POIs per ir.open_world.poi_types
                └── world_renderer ← ties into engine's scene system
```

**Chunk system design (injected into builder context for open_world units):**
- Chunks are square, `ir.open_world.chunk_size_m` metres per side
- Player's active radius = 3 chunks in all directions (streaming)
- LOD levels: full detail within 1 chunk, medium at 2, low-poly billboard at 3
- Procedural: if `ir.open_world.procedural`, biome_generator uses seeded noise; else uses handcrafted placement list from `ir.entities`
- Fast travel: if `ir.open_world.fast_travel`, `poi_spawner` registers POI positions in a `TravelRegistry` contract

**Platform-specific open world:**
- **Roblox**: Workspace streaming (`StreamingEnabled = true`), Terrain API for biomes, Parts for POIs
- **Godot**: `MultiMesh` for vegetation, `WorldEnvironment` for biome transitions, `NavigationServer3D` for pathfinding inside chunks
- **Phaser**: Tilemap chunks loaded asynchronously, `Phaser.Loader.LoaderPlugin` for on-demand assets

---

### Phase 5 — Multi-Service Merge + docker-compose Generation

**`conductor/integrator.py` — service-level merge (extension)**

```python
def merge_services(services: list[Service], contracts: ContractRegistry) -> MergedOutput:
    # Existing: merge N systems → single tree (unchanged for tier 0-1)
    if len(services) == 1:
        return existing_merge_logic(services[0].systems)
    
    # New: merge N services → multi-container tree
    trees = {}
    for svc in services:
        trees[svc.id] = existing_merge_logic(svc.systems)
    
    # Wire cross-service calls using contracts
    for svc in services:
        for system in svc.systems:
            for dep_id in system.external_dependencies:
                dep_contract = contracts.get(dep_id)
                inject_cross_service_client(system, dep_contract, svc.id)
    
    # Generate docker-compose
    compose = generate_docker_compose(services, contracts)
    
    # Fix imports across the whole merged tree
    fix_cross_service_imports(trees, contracts)
    
    return MergedOutput(service_trees=trees, docker_compose=compose)

def generate_docker_compose(services, contracts) -> str:
    # One service per container
    # Environment variables populated from auth_persistence contracts
    # Volume mounts for SQLite persistence units
    # Port mappings from world_server contracts
    # healthcheck derived from the service's /health endpoint in contracts
```

**Roblox multi-place merge:**  
Roblox has no docker-compose. Instead, multi-service maps to multi-place in Roblox:
- Each service → one Roblox Place file
- Cross-service calls → `TeleportService` + cross-server `MessagingService`
- Shared state → `MemoryStoreService` (Roblox's distributed cache)
- Output: `{game_name}.rbxlx` per place + `rojo.json` linking them

---

### CC4 Test Suite

All tests in `tests/test_cc4.py`. Uses stub `GameSpecIR` fixtures (Contract A shape). Does NOT depend on other CCs.

**T4.1 — Asset units emitted per entity**  
Build IR with 5 entities (3 needing sprites, 2 needing 3D models). Assert `asset_decomposer` emits exactly 5 asset units, not 3 or 2.

**T4.2 — Asset units have no inter-dependencies**  
Assert that no asset unit has another asset unit in its `depends_on`. They must be freely parallelizable.

**T4.3 — Code unit → asset unit dependency**  
Build IR where `ship_renderer` system references `frigate` entity. Assert `ship_renderer` unit has `asset_frigate` in its `depends_on`. Repeat with a fantasy RPG IR where `character_renderer` references `elven_archer` entity — assert `character_renderer` has `asset_elven_archer` in its `depends_on`. The DAG wiring must be entity-driven, not ship-specific.

**T4.4 — Entity-driven sprite prompts, not genre prompts**  
Run `_get_sprite_prompts` with 3 entities from a space MMO: `frigate`, `cruiser`, `battleship`. Assert 3 distinct prompts returned. Assert none contain only genre label ("shooter") without entity-specific content. Repeat with 3 entities from a fantasy RPG: `elven_archer`, `stone_golem`, `healing_shrine`. Assert 3 distinct prompts, each referencing the entity name. Assert the two runs produce completely different prompts — same pipeline, different entities, different output.

**T4.5 — Genre is style modifier only**  
Run with space MMO entities, genre="sci-fi". Run again with the same entities but genre="fantasy". Assert entity names appear in both outputs. Assert genre string changes the style description but does not change which entities are generated or how many prompts are returned. Repeat with tycoon entities (`coin_stack`, `factory_building`, `conveyor_belt`) — assert prompts reference those names regardless of genre modifier.

**T4.6 — Roblox asset upload flag**  
Build Roblox IR, run `asset_decomposer`. Assert every asset unit has `upload_via_open_cloud=True` in extras.

**T4.7 — Open world unit tree completeness**  
Build open world IR with `procedural=True`, `fast_travel=True`. Assert `open_world_generator` emits all 5 units: `biome_generator`, `chunk_data_model`, `chunk_loader`, `poi_spawner`, `world_renderer`. Assert `poi_spawner` has `travel_registry` in its `contracts_out`.

**T4.8 — Open world Roblox variant**  
Build Roblox open world IR. Assert `chunk_loader` unit contains `StreamingEnabled` and `Terrain API` references in its builder context.

**T4.9 — docker-compose has one service per IR service**  
Build tier-3 IR with 3 services. Run full merge. Assert `docker-compose.yml` has exactly 3 service blocks.

**T4.10 — Cross-service calls use contract endpoints**  
Build IR where service B calls service A's `/api/fleet` endpoint (registered in ContractRegistry stub). Assert service B's generated client code references the correct host/port, not a hardcoded guess. Repeat with a fantasy RPG IR where service B calls service A's `/api/inventory` endpoint — assert same correct host/port injection. The cross-service client generation must be driven by ContractRegistry lookup, not by domain-specific hardcoding.

**T4.11 — Roblox multi-place output**  
Build Roblox tier-3 IR with 2 places. Assert output contains 2 `.rbxlx` files and a `rojo.json` linking both.

**T4.12 — Single-service merge is unchanged**  
Build tier-1 IR. Assert `integrator.py` produces same output as before this phase (compare against golden fixture).

**T4.13 — Celaris docker-compose builds**  
Build Celaris-spec fixture IR (4 services: Battlefield/Archives/Vault/Lab). Run merge. Assert generated `docker-compose.yml` passes `docker compose config --quiet` validation (no docker daemon required — just config parse).

**T4.14 — Open world chunk verifier integration (coordinate with CC3 stub)**  
Assert that a `chunk_loader` unit output can be parsed by CC3's contract extractor stub and produces a valid `chunk_interface` contract.

---

---

## Integration Pass (after all CCs complete)

Once CC1–CC4 have all passed their own test suites, one final wiring pass connects them:

1. Replace CC2/CC3/CC4's `GameSpecIR` mocks with CC1's real `spec_extractor.py` output
2. Replace CC3/CC4's `Unit` mocks with CC2's real decomposer output
3. Replace CC4's `ContractRegistry` stub with CC3's real `contract_extractor.py`
4. Run the full three-spec test matrix:

| Spec | Pass criteria | L3 cross-service |
|---|---|---|
| Jam-tier Flappy Bird | Byte-identical to Phase 0 golden fixture | N/A — single service |
| Roblox tycoon | Valid Rojo structure, Selene-clean Luau, DataStore in ServerScriptService only | N/A — single place |
| Open world survival RPG | Chunk system units present, biome list from spec round-trips, POI density in bounds | chunk_service → poi_service boundary call passes; shared state round-trip passes |
| RTS (StarCraft-style) | All 10 mandatory RTS units present, pathfinding verifier passes, tech tree depth matches spec | ai_opponent_service → unit_registry_service boundary call passes; auth propagation passes |
| Roblox multi-place MMO | Valid Rojo structure, all places link in rojo.json | MessagingService topics collision-free; TeleportService PlaceIds valid; MemoryStore keys namespaced |
| **Celaris.txt** | 4 services in docker-compose (Battlefield/Archives/Vault/Lab); 100% numeric round-trip from IR (all 16 tables per T1.1); entity count ≥ 50 (6 ship classes + 5 battleship models + 5 carrier models + 30 player characters + mech suit tiers + 4 personal weapons + modules); distinct sprites generated per entity; `intelligence` and `fitting` domains present in IR; compose config validates | All 4 service /health endpoints respond; Battlefield WebSocket gateway reachable; fleet→Vault JWT propagation passes; Archives persistence round-trip passes; Lab Mining Service → Archives write confirmed; graceful degradation: killing Lab returns 503 from Battlefield, not crash |

---

## What This Plan Covers

| Game type | Coverage after this plan |
|---|---|
| Jam games (all platforms) | ✅ Unchanged, regression-protected |
| Indie SP (Godot, Phaser, Pygame) | ✅ Unchanged + domain-aware context |
| Roblox (any genre, any tier) | ✅ Full: Luau, Rojo, Selene, DataStore, monetization, anti-cheat |
| Co-op / multiplayer | ✅ World server, JWT only where needed |
| Fantasy / Sci-Fi MMO | ✅ Multi-service, guild/economy/nation domains |
| Space MMO (Celaris-class) | ✅ 4-service split, ship stat round-trip, per-entity assets |
| **Open World** | ✅ Chunk streaming, biome gen, POI, LOD, fast travel |
| **RTS** | ✅ Pathfinding, fog of war, unit registry, tech tree, AI opponent |
| AAA / hand-crafted levels | ⚠️ System generation works — art direction and level design still need human pass |
