# CC0 — Conductor Merge
## Runs first. CC1–CC5 do not start until CC0's test suite passes.

---

## What CC0 is

CC0 merges the three existing conductors into one unified conductor that has the best of all of them. It modifies existing files directly — this is the only CC that does so. When CC0 is done, the codebase has one conductor that:

- Decomposes any game into a genre-aware DAG of systems (from `game_conductor`)
- Runs a `DesignSubagent` before scaffold (from `game.py`)
- Builds each system with security checklist + cross-file consistency (from `conductor/`)
- Runs the full L1–L4 `GameVerifier` after each system build (from `game.py`)
- Patches up to 12 rounds per system when verification fails (from `game.py`)
- Runs genre-aware balance + economy simulation (from `game.py`)
- Runs parallel async builds for independent systems (from `mmo_conductor`)
- Persists all job state to SQLite so builds survive restarts (from `conductor/state.py`)
- Escalates to Gate for human review when patch budget exhausted (from `conductor/gate.py`)
- Registers contracts per unit so downstream systems consume real interfaces (from `conductor/`)

CC1–CC5 then extend this merged conductor. They do not rebuild it.

---

## Model and subagents

**Model:** Nemotron 3 Ultra
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — merge `decomposer.py` + `models.py` (genre-aware DAG)
- Subagent B — merge `builder.py` (add verifier + patch loop per unit)
- Subagent C — merge `queue.py` (add async parallel execution) + test suite

**Why Nemotron:** CC0 requires architectural judgment on every merge decision. The wrong merge — keeping two conflicting patch loop implementations, wiring the verifier at the wrong point in the queue — breaks everything downstream. This is not a coding task, it's a reasoning task with code as output.

---

## What exists now — the three conductors

### Conductor 1: `conductor/` (the master conductor)
**Location:** `artifacts/prosper-backend/conductor/`
**Strengths:**
- `models.py` — clean `Unit`, `ProjectPlan`, `ContractRegistry` data model
- `builder.py` — security checklist + cross-file consistency validator per unit
- `queue.py` — topological DAG execution, parallel batch support, Gate escalation
- `state.py` — SQLite-backed durable job state (survives restarts)
- `gate.py` — human review checkpoint with approve/reject/skip
- `decomposer.py` — security-first decomposition with mandatory contracts unit

**Missing:** No `GameVerifier`. No patch loop. No genre awareness. No `DesignSubagent`. No game-specific domain knowledge.

### Conductor 2: `routes/game_conductor.py` + `core/game_decomposer.py`
**Location:** `artifacts/prosper-backend/routes/game_conductor.py`
**Strengths:**
- `GameDecomposer` — genre-aware `SystemSpec` DAG with 17 genre fallbacks
- `game_genre_profile.py` — pre-built profiles for space MMO, fantasy MMORPG, etc.
- MCP web research hook before scaffold (research mechanics before building)
- SQLite job persistence in the route itself
- `_build_dep_context()` — dependency context injection per system (well implemented)
- `_scaffold_system()` — production-quality per-system scaffold prompt

**Missing:** No `GameVerifier`. No patch loop. No contracts. No Gate. No security checklist. Systems fail silently and build continues.

### Conductor 3: `routes/game.py`
**Location:** `artifacts/prosper-backend/routes/game.py`
**Strengths:**
- `DesignSubagent` — genre palette + HUD + typography before any scaffold
- `GameVerifier` — full L1–L4 platform-specific verification (the most valuable asset in the codebase)
- Patch loop — up to 6 rounds, verifier result fed as patch context
- Vision revision loop — low Gemini score triggers `DesignSubagent.revise()`
- `generate_test_plan` — per-game test scripts including Roblox TestEZ
- `build_patch_context` — targeted patch context from test failures
- `MultiplayerScaffolder` — auto-wired when `multiplayer=True`
- Balance + economy simulation via `game_balance_validator` + `economy_simulator`
- `maybe_harvest_skill` — post-build skill harvesting for memory system

**Missing:** No DAG decomposition. Builds entire game in one scaffold call. No parallel systems. No contracts. No Gate.

### Conductor 4: `routes/game_conductor_mmo.py`
**Location:** `artifacts/prosper-backend/routes/game_conductor_mmo.py`
**Strengths:**
- Async parallel task execution — backend, godot, UI, balance, economy run concurrently
- `game_stitcher_mmo.py` — MMO-specific stitcher that handles multi-service output

**Missing:** Everything else. Weakest conductor overall — keep parallel execution pattern only.

---

## The merge: exactly what goes where

### `conductor/models.py` — EXTEND (don't replace)

Add `GameSystemUnit` alongside existing `Unit`. This is a game-specific unit subtype that carries game domain fields the generic `Unit` doesn't have:

```
GameSystemUnit extends Unit with:
  - platform: str           # "godot+gdscript", "roblox+lua", etc.
  - genre: str              # "rpg", "rts", "space_mmo", etc.
  - platform_layer: str     # "backend" | "client" | "shared"
  - output_files: list[str] # expected file paths
  - patch_budget: int       # default 12, override per unit type
  - verify_after_build: bool # default True
```

Also add `GameBuildJob` to replace the scattered `Dict[str, Any]` job objects used in all three routes. Typed, SQLite-serialisable.

Keep all existing models unchanged — `Unit`, `ProjectPlan`, `ContractRegistry`, `UnitState`, etc. are used by CC1–CC5.

---

### `conductor/decomposer.py` — REPLACE decompose logic, keep security rules

The existing `decomposer.py` decomposes software projects (APIs, frontends, infra). Keep it for non-game builds.

Add `GameDecomposer` class to the same file, sourced from `core/game_decomposer.py`:

- Accepts game description + platform + genre + multiplayer flag
- Returns `list[GameSystemUnit]` in topological order
- Uses `game_genre_profile.py` to get the right system list for each genre
- Injects the `DesignSubagent` as system 0 (runs before any code system)
- Injects `multiplayer_scaffold` system when `multiplayer=True`
- Injects `balance_validator` system for genres with combat formulas
- Injects `economy_simulator` system for genres with economy rules
- Falls back to 17-genre default system list if LLM decomposition fails

The decomposer must distinguish between:
- **Single-service games** (tier 0–2): one `GameSystemUnit` per game system, all in one service
- **Multi-service games** (tier 3+): `platform_layer` determines which service each unit belongs to

This distinction drives the docker-compose generation in CC4's integrator — CC0 must set `platform_layer` correctly so CC4 has the right signal.

---

### `conductor/builder.py` — ADD verifier + patch loop per unit

This is the most critical merge. The existing `UnitBuilder.build()` method:
1. Calls the LLM to generate files
2. Writes files to disk
3. Validates security checklist
4. Validates cross-file consistency
5. Returns `UnitBuildResult`

Step 5 needs to become:
1. Call LLM → generate files
2. Write files to disk
3. Security checklist validation (existing)
4. Cross-file consistency validation (existing)
5. **Run `GameVerifier` on the written files** (from `game.py`)
6. **If verifier fails and patch budget > 0: patch loop** (from `game.py`)
7. **If patch budget exhausted: escalate to Gate** (existing Gate, new trigger)
8. Return `UnitBuildResult` with verifier result attached

The patch loop inside `UnitBuilder`:
- Max iterations = `unit.patch_budget` (default 12, set in `GameSystemUnit`)
- Each iteration: re-run LLM with verifier error summary as context, rewrite files, re-verify
- On vision score < 6.0: call `DesignSubagent.revise()` and include revised spec in patch prompt
- On test failures: call `build_patch_context()` and use targeted patch context
- Track rounds in `UnitBuildResult.notes`

`GameVerifier` is only called when `unit.verify_after_build=True` (set True for game system units, False for contract/infra units that don't produce runnable code).

The verifier call inside `UnitBuilder.build()`:
```
verifier = GameVerifier(
    project_dir=str(unit_dir),
    game_spec={"platform": unit.platform, "genre": unit.genre, ...},
    emit=emit_fn,
)
result = await verifier.verify()
```

The `UnitBuilder` becomes async to support the verifier (which is already async).

---

### `conductor/queue.py` — ADD async parallel execution

The existing `BuildQueue` runs units sequentially in topological order. Add parallel batch execution sourced from `mmo_conductor`:

`ready_batch()` already exists — it returns all units whose deps are APPROVED. The queue currently doesn't use it for parallel execution. Wire it in:

```
For each batch of ready units:
  - If batch size == 1: build sequentially (existing path)
  - If batch size > 1: run as concurrent asyncio tasks, up to MAX_PARALLEL
  - All units in a batch are independent (no shared deps by definition)
  - Collect results, update states, proceed to next batch
```

`MAX_PARALLEL` stays at 3 (matching the 3 subagents per CC instance).

The queue also gains a `research_hook` — before building the first unit in a job, call the MCP web research from `game_conductor`:
```
if mcp_fetch_connected():
    mechanic_ref = await search_web(f"{genre} {platform} game mechanics patterns")
    inject into first system's build prompt
```

This is best-effort — if MCP isn't connected, skip silently.

---

### `conductor/state.py` — EXTEND with game job fields

The existing SQLite schema tracks projects, units, events, contract change requests. Add:

```sql
ALTER TABLE projects ADD COLUMN genre TEXT;
ALTER TABLE projects ADD COLUMN platform TEXT;
ALTER TABLE projects ADD COLUMN multiplayer INTEGER DEFAULT 0;
ALTER TABLE projects ADD COLUMN design_spec_json TEXT;
ALTER TABLE projects ADD COLUMN balance_report_json TEXT;
ALTER TABLE projects ADD COLUMN economy_report_json TEXT;

ALTER TABLE units ADD COLUMN patch_rounds INTEGER DEFAULT 0;
ALTER TABLE units ADD COLUMN verify_result_json TEXT;
ALTER TABLE units ADD COLUMN vision_score REAL;
```

Migration must be additive — no dropping existing columns. Existing data survives.

---

### `conductor/gate.py` — NO CHANGES

The existing Gate is correct. The only change is that it now triggers in two situations instead of one:
1. Existing: after `UnitBuildResult` is returned (operator reviews before next unit starts)
2. New: when a unit's patch budget is exhausted without passing verification

The second trigger is handled in `UnitBuilder.build()` — it sets `UnitState.AWAITING_REVIEW` and returns early. The queue sees `AWAITING_REVIEW` and calls Gate. Gate already handles this state.

---

### New file: `conductor/game_conductor_route.py`

The three existing routes (`/game/build`, `/game/conductor`, `/game/mmo-conductor`) remain live and unchanged — don't break existing users.

Add a new route at `/game/conductor/v2` that exposes the merged conductor:

```
POST /game/conductor/v2/start      — start a merged conductor job
GET  /game/conductor/v2/{job_id}   — poll with full verifier + patch status
GET  /game/conductor/v2/jobs       — list jobs
GET  /game/conductor/v2/{job_id}/download — download ZIP
```

This is the only new file CC0 creates. Everything else is modifications to existing files.

The route wires together:
1. `GameDecomposer` → `list[GameSystemUnit]`
2. `Store` → persist job
3. `BuildQueue` → execute units in parallel batches
4. Each unit → `UnitBuilder.build()` → verifier → patch loop → Gate if needed
5. After all units approved → `GameStitcher`/`game_stitcher_mmo.py` → ZIP output
6. `maybe_harvest_skill` → post-build skill harvesting

---

### `core/game_asset_pipeline.py` — ADD asset router hook

CC5 builds the tiered asset router (`conductor/asset_fetcher/asset_router.py`) that sources free CC0/CC-BY assets from Kenney, OpenGameArt, and itch.io before falling back to generation APIs. For CC5 to wire in, CC0 must add the registration hook to `game_asset_pipeline.py` now — before CC5 starts.

Add the following to `core/game_asset_pipeline.py`:

```python
# Asset router hook — registered by CC5 (conductor/asset_fetcher/__init__.py)
# If no router is registered, pipeline falls through to generation as normal.
# CC0 writes this hook. CC5 calls register_asset_router() at import time.
_asset_router = None

def register_asset_router(router_fn):
    """
    router_fn signature:
      (entity_id: str, keywords: list[str], asset_type: str) -> AssetResult | None
    Returns None → pipeline proceeds to generation.
    Returns AssetResult → use the sourced asset, skip generation API call.
    """
    global _asset_router
    _asset_router = router_fn
```

Then modify `_gen_sprite()` to check the router before calling the generation API:

```python
async def _gen_sprite(self, name: str, prompt: str) -> AssetResult:
    # Tier 1: try asset router (CC5) before hitting generation API
    if _asset_router is not None:
        keywords = [w for w in name.lower().replace("_", " ").split() if len(w) > 2]
        try:
            routed = await asyncio.to_thread(_asset_router, name, keywords, "sprite")
            if routed is not None:
                return AssetResult(
                    asset_type="sprite", name=name,
                    local_path=routed.file_path,
                    metadata={"source": routed.source_url, "license": routed.license},
                )
        except Exception:
            pass  # router failure is never fatal — fall through to generation

    # Tier 2: generation API (existing code unchanged below)
    try:
        ...
```

Same hook pattern for `_gen_3d_model()` — add router check before `_gen_3d_sloyd()` with `asset_type="model"`.

Do NOT add the hook to `_gen_game_icon()`, `_gen_game_thumbnail()`, `_gen_background_music()`, or `_gen_sfx()` — these are game-specific generated assets that don't map to downloadable packs.

**This is the only change CC0 makes to `core/game_asset_pipeline.py`.** CC4 does the deeper entity-driven rewrite of `_get_sprite_prompts()` and `_get_model_prompts()`. CC0 just adds the hook so CC5 has somewhere to register.

Add two tests to `test_cc0.py`:

**T0.18 — Asset router hook intercepts sprite generation**
Call `register_asset_router(mock_router)` where `mock_router` returns a stub `AssetResult`. Call `_gen_sprite("frigate", "spaceship frigate prompt")`. Assert the generation API (`_generate_image_bytes`) is never called. Assert the returned `AssetResult.local_path` matches the stub.

**T0.19 — Asset router None return falls through to generation**
Call `register_asset_router(lambda *a: None)`. Call `_gen_sprite("frigate", "spaceship")`. Assert `_generate_image_bytes` IS called (router returned None, generation proceeded normally).

---

## What CC0 does NOT do

- Does not implement the `GameSpecIR` schema (CC1)
- Does not implement `asset_decomposer.py` (CC4)
- Does not implement `l3_cross_service.py` (CC3)
- Does not implement the asset router itself (CC5) — only the hook it registers against
- Does not change `/game/build`, `/game/conductor`, or `/game/mmo-conductor` routes
- Does not change `core/game_verifier.py` — uses it as-is
- Does not change `core/game_architect.py` — uses it as-is
- Does not change `core/design_subagent.py` — uses it as-is

---

## CC0 Test Suite

All tests in `tests/test_cc0.py`. Mix of unit tests (mocked) and one integration smoke test.

**T0.1 — GameSystemUnit carries platform + genre**
Build a `GameSystemUnit` with `platform="godot+gdscript"`, `genre="rpg"`. Assert these fields survive a SQLite round-trip through `Store`. Assert `patch_budget` defaults to 12.

**T0.2 — GameDecomposer genre fallback**
Call `GameDecomposer.decompose("RPG game", platform="godot+gdscript", genre="rpg", multiplayer=False)`. Stub the LLM to return invalid JSON. Assert fallback system list is returned (not an exception). Assert `DesignSubagent` system is first in the list.

**T0.3 — GameDecomposer multiplayer injection**
Call with `multiplayer=True`. Assert `multiplayer_scaffold` system is present in the returned list. Assert it has `platform_layer="backend"`.

**T0.4 — GameDecomposer MMO injects balance + economy systems**
Call with genre="space_mmo". Assert both `balance_validator` and `economy_simulator` systems are injected. Assert they depend on core gameplay systems (not first in order).

**T0.5 — UnitBuilder patch loop triggers on verifier failure**
Stub `GameVerifier.verify()` to return `GameVerifyResult(passed=False, errors=["missing canvas"])` for first 2 calls, then `passed=True` on 3rd. Stub LLM. Assert `UnitBuilder.build()` calls the LLM 3 times (initial + 2 patches). Assert final `UnitBuildResult` has `patch_rounds=2` in notes.

**T0.6 — UnitBuilder patch budget exhaustion escalates to Gate**
Stub `GameVerifier.verify()` to always return `passed=False`. Set `unit.patch_budget=3`. Assert after 3 patch rounds, `UnitBuildResult.state == UnitState.AWAITING_REVIEW`. Assert Gate is called.

**T0.7 — UnitBuilder skips verifier for non-game units**
Build a `Unit` (not `GameSystemUnit`) with `kind=UnitKind.CONTRACTS`. Assert `GameVerifier` is never instantiated. Assert `UnitBuildResult` is returned without verifier fields.

**T0.8 — Vision score below threshold triggers DesignSubagent revise**
Stub `GameVerifier.verify()` to return `vision_score=4.5` (below 6.0 threshold). Assert `DesignSubagent.revise()` is called. Assert revised spec is injected into the patch prompt.

**T0.9 — BuildQueue parallel batch executes independent units concurrently**
Build a plan with 3 independent units (no deps between them). Assert `ready_batch()` returns all 3. Assert all 3 `UnitBuilder.build()` calls are launched as concurrent asyncio tasks. Assert total wall time < sum of individual times (parallel speedup confirmed via mock timing).

**T0.10 — BuildQueue sequential for dependent units**
Build a plan: A → B → C (chain). Assert batch sizes are [1, 1, 1] — each unit waits for its dep. Assert build order matches topological order.

**T0.11 — State migration adds game columns without data loss**
Create a `Store` with the old schema (no genre/platform columns). Run migration. Assert old data still present. Assert new columns exist with NULL defaults. Assert no exception.

**T0.12 — Route POST /game/conductor/v2/start returns job_id**
Call the new route with `{"description": "simple platformer", "platform": "phaser+js"}`. Assert 200 response. Assert `job_id` in response. Assert job persisted in SQLite.

**T0.13 — Route GET /game/conductor/v2/{job_id} returns patch_rounds**
Prime a job with `patch_rounds=3`. Assert GET response includes `patch_rounds: 3` and `verify_result` field.

**T0.14 — MCP research hook skips gracefully when not connected**
Stub `mcp_fetch_connected()` to return False. Run a full queue execution. Assert no exception. Assert build proceeds without research context.

**T0.15 — Skill harvesting called after successful build**
Stub the full pipeline to succeed. Assert `maybe_harvest_skill` is called exactly once after the build with `task_type="game_build"`.

**T0.16 — Existing routes unaffected**
Assert `/game/build`, `/game/conductor`, `/game/mmo-conductor` routes still register and return 200 on their list endpoints. CC0 must not break them.

**T0.17 — Regression: jam-tier game builds without patch loop**
Build a `GameSystemUnit` with `patch_budget=0` and `verify_after_build=False`. Assert `GameVerifier` never called. Assert build completes in one LLM call. This is the fast path for tier-0 jam games.

---

## Completion criteria

CC0 is done when:
1. `pytest tests/test_cc0.py` exits 0 with all 19 tests passing
2. `/game/conductor/v2/start` accepts a game description and returns a job that runs to completion in a smoke test with a real phaser+js platformer description
3. The three existing routes (`/game/build`, `/game/conductor`, `/game/mmo-conductor`) still pass their own smoke tests
4. CC1–CC5 can be given this codebase and their pre-agreed contracts still hold

Only then do CC1–CC5 start.
