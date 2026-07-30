# Prosper v5.51 — Master Capability Reference
> **P.R.O.S.P.E.R** — Proactive Recursive Orchestration System for Persistent Execution & Reasoning  
> Self-hosted AI orchestration studio for autonomous game development, debugging, and continuous improvement.

---

## What's New in v5.51 — GDD Upload & Memory Library

### Hermes Agent Features (H1-H8)

#### H1: GDD Upload UI Component (`components/GDDUpload.tsx`)
- **Upload GDD button** added to Build tab in GamePage
- **File picker** that accepts: PDF, TXT, DOCX, MD
- **Upload progress bar** showing chunking status
- **Success message** with GDD name and chunk count
- **Auto-fill** description from uploaded GDD

#### H2: Memory Library Tab (`pages/MemoryLibraryPage.tsx`)
- **New tab** in Game Builder UI called "Memory Library"
- **Lists all GDDs** uploaded by the current user
- **Displays**: name, upload date, chunk count, file size
- **Delete button** per GDD with confirmation
- **Refresh button** to reload the list
- **Click to select** a GDD for build context

#### H3: Build from Memory UI (`components/GDDUpload.tsx`)
- **Dropdown selector** in Build tab
- **Shows all GDDs** from Memory Library
- **Selecting a GDD** sets it as context for the next build
- **GDDBadge component** shows which GDD was used on build cards
- **Displays**: GDD name, chunk count, file size in dropdown

#### H4: `/upload-gdd` Endpoint (`routes/gdd_upload.py`)
- **Accepts**: PDF, TXT, DOCX, MD files (max 10 MB)
- **Smart chunking** on section boundaries (headers, double newlines)
- **Max 8,000 tokens** per chunk, minimum 500 tokens
- **Sends each chunk** to `/learn` sequentially
- **Tags all chunks** in memory under `gdd:{gdd_id}`
- **Returns**: GDD ID, name, chunk count, status, file size, upload date

#### H5: `/memory/gdds` Endpoint (`routes/gdd_upload.py`)
- **GET `/memory/gdds`** — Returns list of all uploaded GDDs
- **GET `/memory/gdds/{id}`** — Returns all chunks for a specific GDD
- **DELETE `/memory/gdds/{id}`** — Deletes a GDD and all its chunks
- **Used by**: Memory Library UI and Build from Memory dropdown

#### H6: LiteLLM Virtual Keys (`litellm_config_v551.yaml`)
- **Separate keys** for each agent (Hermes, CC1, CC2)
- **TPM limits**:
  - Hermes: 1M tokens/minute
  - CC1: 1.5M tokens/minute
  - CC2: 2M tokens/minute
- **Prevents rate limit sharing** between agents
- **Each agent uses its own key** in config

#### H7: Startup Script Update (`start_prosper_dev.sh`)
- **Health checks** for new v5.51 endpoints:
  - `/upload-gdd` endpoint availability
  - `/memory/gdds` endpoint availability
- **All 6 original services** still start correctly
- **Tested**: All endpoints return 200 after running the script

#### H8: README Documentation Update
- **GDD upload flow** documented
- **New endpoints** documented with examples
- **Scope ratio table** for Celaris benchmark
- **Celaris benchmark** section added

---

## Scope Ratio Table (Celaris Benchmark)

| Scope | Servers | Services | Files | Example |
|---|---|---|---|---|
| Small | 1 | 3 | ~20 | Single-player platformer |
| Medium | 2 | 6 | ~50 | Multiplayer shooter |
| Large | 3 | 9 | ~90 | MMO-lite with guilds |
| Epic | 4 | 11+ | 120–165+ | **Celaris** |

Celaris sets the ratio. Everything else scales down from it.

---

## Celaris Benchmark

Prosper v5.51 uses **Celaris** as the ceiling reference to estimate scope for any game:
- **165+ files** for epic scope
- **4 servers** with 11+ services
- **All numerical constants** extracted from GDD
- **No placeholder values** in generated code
- **docker-compose.yml** covers all 4 servers

When the GDD analysis phase runs, Prosper uses Celaris as the ceiling reference.

---

# Prosper v5.4 — Master Capability Reference

> **P.R.O.S.P.E.R** — Proactive Recursive Orchestration System for Persistent Execution & Reasoning  
> Self-hosted AI orchestration studio for autonomous game development, debugging, and continuous improvement.

---

## What's New in v5.4 — Roblox Monetization, Anticheat & Godot Command Layer

### Roblox — Critical

#### 1. Six-Channel Monetization Scaffold (`core/roblox_monetization_manager.py`)
- Generates **Luau server + client files** for all 6 Roblox revenue channels: GamePass, Developer Product, Subscription, Rewarded Ad, Immersive Ad, UGC Avatar Item
- Auto-infers channels from GDD spec (or uses sensible defaults)
- `ProcessReceipt` auto-grants currency/boost based on product name
- Token-bucket rate limiting on remote events baked in
- **Endpoint:** `POST /roblox/monetization/preview`

#### 2. Roblox-Aware Economy Simulator (`core/economy_simulator.py` — extended)
- `RobloxEconomyConfig` — models all 5 revenue channels with configurable rates
- `simulate_roblox_revenue(ccu, config, days)` — 30-day Monte Carlo projection by channel
- Channel breakdown: gross Robux, net Robux, net USD at DevEx
- **Endpoint:** `POST /roblox/economy/simulate`

#### 3. DataStore Architecture Generator (`core/roblox_datastore_architect.py`)
- Generates `DataManager.server.lua` + `DataSchema.lua` with production-grade safety:
  - Exponential backoff retry (3 attempts, 2^n × 0.5s)
  - Session locking (steals stale locks > 30s old)
  - Backup store via `OrderedDataStore` for leaderboard fallback
  - Rate limit budget tracker (60 + numPlayers×10 req/min)
  - Auto-save loop (configurable interval) + `BindToClose` flush
  - Schema migration: version field, missing-key defaults on load
- **Endpoint:** `POST /roblox/datastore/generate`
- **Replaces** LLM-generated DataManager in the architect pipeline

#### 4. Subscription Infrastructure (`core/roblox_subscription_system.py`)
- Three generated files: `SubscriptionService.server.lua`, `SubscriptionClient.client.lua`, `SubscriptionGate.server.lua`
- Multi-tier support (Bronze / Silver / Gold or custom)
- Grace period enforcement (configurable per tier, default 7 days)
- `HasAccess()` checks both active + grace-period subscribers
- Zone/area gating via `Touched` triggers on `GateTrigger` named parts
- **Endpoint:** `POST /roblox/subscription/generate`

### Roblox — Important

#### 5. Anti-Exploit / AntiCheat — ALL Platforms (`core/game_anticheat_generator.py`)
Generates native anticheat for **all 5 game platforms**:

| Platform | Generated File | Technique |
|----------|---------------|-----------|
| roblox+lua | `AntiCheat.server.lua` | Heartbeat position delta, fly detection, ProcessReceipt firewall |
| godot+gdscript | `scripts/AntiCheat.gd` | Autoload, RPC position validation, token bucket |
| phaser+js | `server/anticheat.js` | Socket.io middleware, position delta, stat guard |
| pygame | `server/anticheat.py` | Server-side class, hypot speed check |
| unity+csharp | `Assets/Scripts/AntiCheat.cs` | `NetworkBehaviour`, `DisconnectClient` |

All implementations: position delta speed validation, token-bucket rate limiting, stat sanity/overflow guard, kick on threshold violations.

**Automatically injected** into multiplayer game builds by the architect pipeline (`augment_roblox_build`, `augment_godot_build`).

#### 6. Live Ops Content Calendar (`core/live_ops_planner.py`)
- LLM-generates a 12-week event calendar themed to the game's genre
- Fallback: 12-week rotation template (launch → challenges → seasonal → pass → double rewards → community → anniversary)
- Generates platform-specific event framework files:
  - Roblox: `EventManager.server.lua`, `LimitedTimePass.server.lua`, `WeeklyChallenge.server.lua`
  - Godot: `EventManager.gd` autoload
  - JS: `eventManager.js`
- **Endpoint:** `POST /roblox/live-ops/plan`

#### 7. Regional Pricing Tables (`core/roblox_regional_pricing.py`)
- 35 regions with PPP multipliers (US = 1.0 baseline)
- Prices snapped to Roblox valid price points (5, 10, 15, 25, 50 … 20000 R$)
- `suggest_optimal_base_price(target_usd, ccu)` — reverse-calculates recommended base price
- Generates `RegionalPricing.lua` module using `LocaleService:GetLocaleForPlayer`
- Roblox DAU distribution included for weighted revenue modeling
- **Endpoint:** `POST /roblox/pricing/regional`

#### 8. Roblox-Native Test Runner (`core/roblox_test_runner.py`)
- **Strategy 1:** remodel CLI — injects TestEZ runner, captures structured output
- **Strategy 2:** Roblox Open Cloud Luau Execution Sessions API
- **Strategy 3:** Static fallback — counts test files, suggests remodel install
- Parses TestEZ output: passed/failed/skipped counts + individual failure lines
- **Endpoint:** `POST /roblox/test/run`

### Roblox — Nice to Have

#### 9. Creator Rewards Optimizer (`core/roblox_creator_rewards_optimizer.py`)
- Models Creator Rewards payout (5 R$/active-spender/10min) vs session length
- Catalog of 10 session-extension mechanics with revenue impact per 100 CCU
- Detects missing mechanics by scanning game spec description
- LLM generates 3 actionable recommendations per game
- **Endpoint:** `POST /roblox/creator-rewards/analyze`

#### 10. UGC Avatar Item Generator (`core/roblox_ugc_generator.py`)
- LLM generates N item concepts (Hat, Face, Accessory, Bundle) themed to the game
- Price-snapped to Roblox ranges per type (Hat: 50–250, Bundle: 500–1500)
- Generates: `ugc_concepts.json`, `ugc_submission_guide.md`, `item_pricing_analysis.md`, `UGCItems.lua`
- `UGCItems.lua` provides `PlayerOwnsItem()` for in-game perk gating
- **Endpoint:** `POST /roblox/ugc/generate`

### Godot — Critical

#### 11. Bidirectional Scene Commands (`addons/prosper/ui/ProsperDock.gd` + `core/godot_command_dispatcher.py`)
- Backend dispatches 12 commands to the running Godot editor over WebSocket
- Plugin handles `{"type": "command", "command": "...", "params": {...}, "cmd_id": "..."}` and replies with `{"type": "command_result", ...}`
- **Endpoint:** `POST /godot/command`

| Command | Effect |
|---------|--------|
| `open_scene` | Opens scene by `res://` path |
| `select_node` | Selects node in Scene dock + Inspector |
| `set_property` | Sets a node property value |
| `play` | Starts the game (main scene) |
| `stop` | Stops the running game |
| `focus_node` | Selects + refreshes Inspector |
| `reload_scene` | Reloads current scene from disk |
| `run_script` | Executes arbitrary GDScript (with `func run():`) |
| `screenshot` | Captures editor viewport as base64 PNG |
| `press_action` | Fires `InputEventAction` pressed |
| `release_action` | Fires `InputEventAction` released |
| `wait_frames` | Awaits N `process_frame` signals |
| `assert_node_property` | Asserts a node property equals expected value |

### Godot — Important

#### 12. Headless Scene Previews (`core/godot_generator.py` + `GET /godot/previews/{build_id}`)
- Builds now call `godot --headless --screenshot` after export
- PNGs stored at `/tmp/prosper_previews/{build_id}/`
- **Endpoint:** `GET /godot/previews/{build_id}` + `GET /godot/preview-image/{build_id}/{filename}`

#### 13. Scene Tree JSON (`core/tscn_parser.py`)
- Parses Godot 4 `.tscn` files into structured Python dicts (no engine needed)
- Builds nested children tree, detects script paths via `ext_resource` references
- `scene_to_tree_text()` — human-readable indented tree for LLM prompts
- **Endpoint:** `POST /godot/parse-scene`

#### 14. Autonomous Gameplay via Plugin (`core/godot_test_driver.py`)
- Replaces Puppeteer for Godot L3/L4 verification
- Drives test plans through the plugin WebSocket: press/release actions, wait frames, screenshots, node assertions
- Genre-aware auto-generated test plans (platformer, shooter, RPG, racing, generic)
- **Endpoint:** `POST /godot/test/run`

#### 15. Godot Export Presets (`core/godot_export_presets.py`)
- Generates `export_presets.cfg` for: Web, Windows, macOS, Linux, Android, iOS
- All platform options set to sensible defaults (x86_64 / ARM64 architectures, embed PCK, etc.)
- **Endpoint:** `POST /godot/export-presets/generate`
- **Auto-injected** into Godot builds by `augment_godot_build()`

### Godot — Nice to Have

#### 16. Shader Generator (`core/godot_shader_generator.py`)
- Genre-mapped `.gdshader` files, 8 genres → 8 shader families:
  - retro/pixel → **CRT scanlines + chromatic aberration** (canvas_item)
  - stylized/toon → **Cel shading + outline** (spatial)
  - adventure/rpg → **Water** (spatial, animated normals + Fresnel)
  - sci_fi/shooter → **Neon glow / bloom** (canvas_item, luminance threshold)
  - horror → **Vignette + film grain** (canvas_item, animated noise)
  - survival → **Weather overlay** (canvas_item, rain streaks + fog)
- Generates `.tres` ShaderMaterial resource files + application guide
- **Endpoint:** `POST /godot/shaders/generate`
- **Auto-injected** into Godot builds by `augment_godot_build()`

#### 17. Plugin Marketplace Submission Helper (`core/godot_asset_library_exporter.py`)
- Generates: `plugin.cfg`, `asset_library_description.md`, `submission_checklist.md`, `README_PLUGIN.md`
- Complete submission checklist + Asset Library field values
- **Endpoint:** `POST /godot/asset-library/package`

### Cross-Cutting

#### 18. GDScript Type Hint Enforcer (`core/gdscript_linter.py` — extended)
- `enforce_type_hints(content, file_path)` — rewrites GDScript source adding inferred type hints
- Infers types from RHS: int literals, float, String, bool, Array, Dictionary, Vector2/3, Color, etc.
- `enforce_type_hints_batch(files)` — batch rewrite of all `.gd` files in a project
- **Endpoint:** `POST /godot/enforce-types`

---

## What's New in v5.3 — Custom 3D Models & AI Music

### Real 3D Model Generation (Two-Provider Pipeline)

| Provider | Speed | Quality | When Used |
|---|---|---|---|
| **Sloyd.ai** | ~5s | Game-native, rigged | Primary (set SLOYD_API_KEY) |
| **Meshy AI** | ~30-90s | Highest fidelity | Fallback (set MESHY_API_KEY) |
| Prompt file | instant | Manual | When neither key is set |

- Sloyd.ai is **platform-agnostic** — 3D models generated for Godot, Phaser, Pygame too
- Meshy AI: two-stage pipeline: preview mesh → optional texture refinement pass
- 17 genres × 3-5 model prompts = 51-85 models auto-generated per build

### Real AI Music Generation (Three-Tier)

| Tier | Provider | What It Does |
|---|---|---|
| **1 (primary)** | **Stable Audio** | AI-composes 90s genre-tuned music loop |
| **2 (fallback)** | Freesound API | Downloads royalty-free library tracks |
| **3 (final)** | Prompt file | Manual generation instructions |

### Real Sound Effects (ElevenLabs + Stable Audio)

| Tier | Provider | Notes |
|---|---|---|
| **1** | ElevenLabs Sound Effects API | Best quality per-prompt SFX |
| **2** | Stable Audio | Duration from prompt text |
| **3** | Prompt file | Manual fallback |

---

## What's New in v5.2

### Debugging & Inspection, Profiling, Regression Testing

| Tier | Endpoints |
|---|---|
| Tier 1 — Debugging | `/inspect/memory`, `/inspect/assets`, `/inspect/lint`, `/inspect/validate`, `/inspect/sessions` |
| Tier 2 — Profiling | `/perf/phaser`, `/perf/godot`, `/perf/regression`, `/perf/baseline` |
| Tier 3 — Regression | `/regression/record`, `/regression/report`, `/regression/regressions`, `/regression/flaky` |
| Tier 9 — GDScript Linter | 14 rules: GODOT3 errors, SAFETY warnings, PERF warnings, STYLE info |
| Tier 10 — Builder UI | `/builder`, `/builder/start`, `/builder/stream`, `/builder/preview` |
| CI/CD Webhooks | `/webhook/github`, `/webhook/gitlab`, `/webhook/status` |

---

## Architecture

```
prosper-backend/
├── main.py                          # FastAPI app, all router registrations
├── core/
│   ├── game_architect.py            # Platform/genre detection + build wiring [v5.4: augment_roblox_build, augment_godot_build]
│   ├── game_verifier.py             # L1–L4 multi-layer verification [v5.4: anticheat injection, Godot test driver]
│   ├── economy_simulator.py         # Monte Carlo economy sim [v5.4: RobloxEconomyConfig, simulate_roblox_revenue]
│   ├── multiplayer_scaffolder.py    # WebSocket server gen [v5.4: scaffold_with_anticheat for all platforms]
│   ├── gdscript_linter.py           # 14-rule GDScript linter [v5.4: enforce_type_hints, enforce_type_hints_batch]
│   │
│   ├── roblox_monetization_manager.py  # [NEW v5.4] Six-channel monetization scaffold
│   ├── roblox_subscription_system.py   # [NEW v5.4] Subscription tiers, grace period, zone gating
│   ├── roblox_regional_pricing.py      # [NEW v5.4] PPP regional pricing, Lua module gen
│   ├── roblox_datastore_architect.py   # [NEW v5.4] Production DataStore + DataSchema Luau files
│   ├── roblox_test_runner.py           # [NEW v5.4] TestEZ via remodel CLI + Open Cloud fallback
│   ├── roblox_creator_rewards_optimizer.py # [NEW v5.4] Session extension mechanic optimizer
│   ├── roblox_ugc_generator.py         # [NEW v5.4] UGC avatar item concept + submission package
│   ├── game_anticheat_generator.py     # [NEW v5.4] Cross-platform anticheat (all 5 platforms)
│   ├── live_ops_planner.py             # [NEW v5.4] 12-week live ops calendar + event framework
│   ├── godot_command_dispatcher.py     # [NEW v5.4] 12-command async dispatch via WebSocket
│   ├── tscn_parser.py                  # [NEW v5.4] .tscn → structured Python dict + tree text
│   ├── godot_test_driver.py            # [NEW v5.4] Autonomous gameplay test via plugin
│   ├── godot_export_presets.py         # [NEW v5.4] export_presets.cfg for 6 platforms
│   ├── godot_shader_generator.py       # [NEW v5.4] Genre-mapped .gdshader files (8 families)
│   ├── godot_asset_library_exporter.py # [NEW v5.4] Asset Library submission package
│   │
│   ├── godot_error_loop.py          # Autonomous Godot fix engine
│   ├── godot_generator.py           # 15+ genre game generators
│   ├── game_stitcher.py             # Incremental file writer
│   ├── roblox_client.py             # Open Cloud API wrapper
│   ├── memory_inspector.py          # Memory snapshots
│   ├── perf_profiler.py             # FPS/draw-call profiling
│   ├── regression_tracker.py        # Per-patch test result persistence
│   ├── build_cache.py               # SHA-256 hash cache
│   ├── dependency_graph.py          # GDScript/JS import DAG
│   ├── asset_validator.py           # Asset format validation
│   ├── session_recorder.py          # Test session replay
│   ├── skill_registry.py            # Game-native skill schema
│   └── game_seeds.py                # 24 curated /learn seed topics
├── routes/
│   ├── roblox.py                    # [v5.4: +10 new endpoints] Roblox Open Cloud + monetization
│   ├── godot.py                     # [v5.4: +9 new endpoints] Godot WS bridge + commands
│   ├── inspect.py                   # Memory/asset/lint/validate
│   ├── perf.py                      # Profiling endpoints
│   ├── regression.py                # Regression test endpoints
│   ├── webhook.py                   # GitHub/GitLab CI/CD webhooks
│   ├── builder_ui.py                # HTML builder UI + SSE stream
│   └── search_mechanic.py           # Triple-source mechanic research
└── addons/prosper/
    ├── plugin.gd + plugin.cfg       # Master Godot 4 editor plugin
    ├── ProsperDebugger.gd           # Runtime error capture
    ├── ProsperLSPTap.gd             # LSP diagnostic stream
    ├── ProsperFileWriter.gd         # Safe disk writer
    ├── ProsperGameMonitor.gd        # In-game error relay
    ├── ProsperMemoryMonitor.gd      # Memory polling
    ├── ProsperProfiler.gd           # Frame-time profiling
    ├── ProsperLinter.gd             # GDScript lint on save
    └── ui/ProsperDock.gd            # [v5.4: +12-command dispatch layer] Editor dock UI
```

---

## New API Endpoints in v5.4

### Roblox Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/roblox/monetization/preview` | Six-channel monetization scaffold files |
| `POST` | `/roblox/economy/simulate` | Roblox-aware revenue projection by channel |
| `POST` | `/roblox/datastore/generate` | Production DataManager + DataSchema files |
| `POST` | `/roblox/subscription/generate` | Subscription tier system (server + client + gate) |
| `POST` | `/roblox/pricing/regional` | PPP regional pricing table + Lua module |
| `POST` | `/roblox/test/run` | TestEZ via remodel CLI / Open Cloud |
| `POST` | `/roblox/creator-rewards/analyze` | Session extension optimizer |
| `POST` | `/roblox/ugc/generate` | UGC avatar item concepts + submission package |
| `POST` | `/roblox/live-ops/plan` | 12-week live ops calendar + event framework |

### Godot Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/godot/command` | Dispatch command to Godot editor session |
| `GET`  | `/godot/command/sessions` | List active Godot editor sessions |
| `POST` | `/godot/parse-scene` | Parse .tscn → JSON scene tree |
| `GET`  | `/godot/previews/{build_id}` | List headless screenshot preview URLs |
| `GET`  | `/godot/preview-image/{build_id}/{filename}` | Serve preview PNG |
| `POST` | `/godot/test/run` | Autonomous gameplay test via plugin |
| `POST` | `/godot/export-presets/generate` | export_presets.cfg for all platforms |
| `POST` | `/godot/shaders/generate` | Genre-appropriate .gdshader files |
| `POST` | `/godot/asset-library/package` | Asset Library submission package |
| `POST` | `/godot/enforce-types` | Rewrite GDScript files with type hints |

---

## Environment Variables

| Variable | Default | Purpose |
|---|---|---|
| `ROBLOX_API_KEY` | `` | Roblox Open Cloud API key |
| `ROBLOX_UNIVERSE_ID` | `` | Default universe ID for builds |
| `ROBLOX_CREATOR_ID` | `` | Creator ID (user or group) |
| `PROSPER_REGRESSION_DB` | `/data/prosper_regression.jsonl` | Regression test persistence |
| `PROSPER_BUILD_CACHE` | `/data/prosper_build_cache.json` | Build cache |
| `PROSPER_SESSION_DIR` | `/data/prosper_sessions` | Session recordings |
| `PROSPER_SKILLS_DB` | `/data/prosper_skills.jsonl` | Game skill registry |
| `PROSPER_WEBHOOK_SECRET` | `` | HMAC secret for GitHub webhooks |
| `PROSPER_MAX_TEXTURE_MB` | `8` | Texture size warning threshold |
| `PROSPER_BUILDER_ALLOW_EXEC` | `0` | Set to `1` to enable Godot headless profiling |
| `GODOT_BIN` | `` | Path to Godot 4 binary |
| `STABLE_AUDIO_API_KEY` | `` | Stability AI music + SFX |
| `MESHY_API_KEY` | `` | Meshy AI 3D models |
| `AGENT_SERVICE_URL` | `http://localhost:3001` | Puppeteer agent for Phaser profiling |

---

## Installing the Godot Plugin

1. Copy `addons/prosper/` into your Godot project's `addons/` folder
2. In Godot: **Project → Project Settings → Plugins → Prosper → Enable**
3. Ensure Prosper backend is running: `python main.py` (default port 8000)
4. The Prosper dock appears in the editor — connection status shown top-right

**v5.4:** The plugin now accepts backend commands. The backend can open scenes, select nodes, take screenshots, simulate input, and run assertions — all without leaving the editor.

---

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Start Prosper
python main.py

# Open the game builder UI
open http://localhost:8000/builder

# Generate Roblox monetization scaffold
curl -X POST http://localhost:8000/roblox/monetization/preview \
  -H "Content-Type: application/json" \
  -d '{"game_spec": {"title": "Dragon RPG", "genre": "rpg", "monetization": {"channels": ["GAMEPASS", "DEVELOPER_PRODUCT", "SUBSCRIPTION"]}}}'

# Simulate Roblox revenue
curl -X POST http://localhost:8000/roblox/economy/simulate \
  -H "Content-Type: application/json" \
  -d '{"ccu": 500, "gamepass_price_robux": 150, "avg_session_minutes": 15}'

# Generate regional pricing
curl -X POST http://localhost:8000/roblox/pricing/regional \
  -H "Content-Type: application/json" \
  -d '{"base_robux_price": 100}'

# Dispatch a command to the Godot editor
curl -X POST http://localhost:8000/godot/command \
  -H "Content-Type: application/json" \
  -d '{"session_id": "my-session", "command": "screenshot", "params": {}}'

# Parse a Godot scene tree
curl -X POST http://localhost:8000/godot/parse-scene \
  -H "Content-Type: application/json" \
  -d '{"content": "[gd_scene]\n[node name=\"Root\" type=\"Node2D\"]"}'

# Enforce type hints on GDScript files
curl -X POST http://localhost:8000/godot/enforce-types \
  -H "Content-Type: application/json" \
  -d '{"files": {"player.gd": "var speed = 200\nvar health = 100\n"}}'

# Generate anticheat for Godot multiplayer game
curl -X POST http://localhost:8000/godot/shaders/generate \
  -H "Content-Type: application/json" \
  -d '{"genre": "horror"}'

# Research a mechanic
curl -X POST http://localhost:8000/search/mechanic \
  -H "Content-Type: application/json" \
  -d '{"mechanic":"double_jump","platform":"godot","genre":"platformer"}'
```
