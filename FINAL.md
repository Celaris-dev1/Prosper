# 🎯 PROSPER FULL DEBUG PLAN — 4 CC Instances × 2 Subagents Each

Based on deep analysis of the entire Prosper codebase (266 core Python files, 50+ route modules, game dev pipeline, content creation, Roblox/Godot/Phaser subsystems, memory systems, narrative, monetization, live ops, etc.), here's the complete debugging strategy.

---

## 📋 ARCHITECTURE OVERVIEW

**Prosper = 6 Core Services + React UI + 11 Major Subsystems:**

| Service | Port | Purpose |
|---------|------|---------|
| **Prosper API** (FastAPI) | 8000 | Main orchestrator, 50+ route modules |
| **Puter.js Sidecar** | 3099 | Free LLM proxy (fallback chain step 1) |
| **Browser Agent** (Puppeteer) | 3001 | Web scraping, game testing, WhatsApp |
| **PostgreSQL** | 5432 | Primary DB (users, games, payments) |
| **Redis** | 6379 | Celery queue, caching, Layer 2 memory |
| **Prosper UI** (React/Vite) | served by API | 35-page dashboard |

**11 Major Subsystems:**
1. **Core Orchestration** (autonomous runner, foreman, builder, intent router)
2. **Game Dev Pipeline** (architect → decomposer → stitcher → verifier → test runner)
3. **MMO Conductor** (parallel backend/UI/Godot/balance/economy generation)
4. **Roblox Ecosystem** (Open Cloud, monetization, subscriptions, UGC, DataStore, Creator Rewards)
5. **Godot Pipeline** (export presets, shaders, test driver, TSCN parser)
6. **Content Creation** (YouTube, viral, B-roll, thumbnails, scripts)
7. **Narrative System** (quest graphs, dialogue trees, 4-platform runtime)
8. **Memory Trilogy** (Sensory/Working/Deep + Vector/Graph semantic search)
9. **Asset Router** (OpenGameArt, Kenney, itch.io, Freesound, Coverr, Luma, Meshy)
10. **MCP System** (Model Context Protocol client + server)
11. **Learning/Licensing/Payments** (skill registry, license validator, Stripe/Paystack)

---

## 🎯 4 CC INSTANCES × 2 SUBAGENTS = 8 TOTAL AGENTS

### **CC1: CORE ORCHESTRATION & INFRASTRUCTURE**
| Subagent | Focus | Key Files to Debug |
|----------|-------|-------------------|
| **CC1-SA1** | API Gateway + Route Health | `main.py` (all 50+ routers), `core/llm.py`, `core/cost_router.py`, `routes/llm_providers.py`, `routes/activation.py`, `routes/health.py` |
| **CC1-SA2** | Memory Trilogy + Vector/Graph | `memory/layer1.py`, `layer2.py`, `layer3.py`, `vector_store.py`, `graph_store.py`, `retrieval.py`, `crystallizer.py`, `routes/memory.py`, `routes/memory_browser.py` |

**Test Matrix:**
- [ ] All 50+ route modules import without error
- [ ] `/health` returns healthy (SQLite + Redis + ≥1 LLM key)
- [ ] LLM fallback chain works: Puter → Google → Groq → OpenRouter → OpenAI → TokenMix
- [ ] Sensory memory trims at 200 messages with importance weighting
- [ ] Working memory (Upstash) stores/retrieves task state + crystal hooks
- [ ] Deep memory (Telegram) archives crystals with sectioning for large ones
- [ ] Vector store HNSW (M=64, ef=128) + BM25 hybrid search works
- [ ] Graph store entity embeddings (T1-D) semantic search works
- [ ] Crystallizer quality gate: hallucination guard + source ranker + contradiction check
- [ ] Budget tracking per job_id prevents runaway LLM costs

---

### **CC2: GAME DEV PIPELINE (SINGLE-PLAYER + MULTIPLAYER)**
| Subagent | Focus | Key Files to Debug |
|----------|-------|-------------------|
| **CC2-SA1** | Single-Player Build Pipeline | `core/game_architect.py`, `game_decomposer.py`, `game_stitcher.py`, `game_verifier.py`, `game_test_planner.py`, `game_test_patcher.py`, `routes/game.py`, `routes/game_conductor.py` |
| **CC2-SA2** | MMO Conductor + Multiplayer | `core/mmo_backend_generator.py`, `game_conductor_mmo.py`, `game_ui_architect.py`, `multiplayer_scaffolder.py`, `routes/game_conductor_mmo.py`, `routes/game_assets.py` |

**Test Matrix:**

**Single-Player (6 platforms × 17 genres):**
- [ ] Roblox (Luau) — ServerScriptService/ReplicatedStorage/StarterPlayerScripts structure
- [ ] Phaser 3 (JS) — Vite + ES6 + Arcade/Matter physics + package.json
- [ ] Godot 4 (GDScript) — CharacterBody2D/3D + NavigationAgent + Autoloads
- [ ] Pygame (Python) — Sprite groups + 60fps loop + pytest tests
- [ ] Unity (C#) — MonoBehaviour + ScriptableObjects + NavMeshAgent
- [ ] Unreal (C++) — Blueprint-exposed + GameplayAbilitySystem hooks
- [ ] DesignSubagent runs first: palette + HUD + typography injected into scaffold
- [ ] GameVerifier L1-L4: syntax → build → launch → vision score
- [ ] TestEZ (Roblox) / Jest (Phaser) / GDUnit (Godot) / pytest (Pygame) generated
- [ ] Patch loop: verifier failures → targeted patches → re-verify (max 6 rounds)
- [ ] Vision revision loop: score < 6 → DesignSubagent.revise() → re-patch
- [ ] Asset pipeline: sprites/3D/SFX/music generated per genre

**MMO Conductor (Parallel Systems):**
- [ ] Backend: FastAPI microservices (game_server, database, account, business)
- [ ] UI: React/Zustand + WebSocket client + router config
- [ ] Godot: Full project with autoloads, scenes, export presets
- [ ] Balance: Monte Carlo combat simulation (200 sims/matchup)
- [ ] Economy: Agent-based simulation (300 players × 90 days)
- [ ] Assets: Free asset fetch from OpenGameArt/Kenney/itch.io
- [ ] Conflict checker: API contract mismatches, port collisions, schema drift
- [ ] Stitcher: ZIP with manifest + docker-compose.yml

---

### **CC3: ROBLOX ECOSYSTEM + CONTENT CREATION**
| Subagent | Focus | Key Files to Debug |
|----------|-------|-------------------|
| **CC3-SA1** | Roblox Open Cloud + Monetization | `core/roblox_client.py`, `roblox_monetization_manager.py`, `roblox_datastore_architect.py`, `roblox_subscription_system.py`, `roblox_regional_pricing.py`, `roblox_creator_rewards_optimizer.py`, `roblox_ugc_generator.py`, `roblox_test_runner.py`, `roblox_live_ops_planner.py`, `routes/roblox.py` |
| **CC3-SA2** | Content Pipeline + Narrative | `routes/youtube.py`, `viral.py`, `broll.py`, `remotion.py`, `capcut.py`, `narrative.py`, `narrative_generator.py`, `narrative_quest_graph.py`, `routes/narrative.py`, `core/gdd_parser.py`, `gdd_ingestor.py` |

**Test Matrix:**

**Roblox Open Cloud:**
- [ ] `/roblox/status` → API key configured
- [ ] `/roblox/build` → natural language → Luau files → stitch → zip → upload → publish
- [ ] DataStore architect: schema v1 + migration + backup store + session lock + rate budget
- [ ] Monetization 6 channels: Gamepass + DeveloperProduct (ProcessReceipt) + Subscription + RewardedAd + ImmersiveAd + AvatarItem
- [ ] Regional pricing: PPP multipliers → valid Roblox price points + Lua module
- [ ] Creator Rewards: session analysis → mechanic recommendations + USD uplift calc
- [ ] UGC generator: themed concepts → submission package (no Studio upload)
- [ ] TestEZ runner: remodel CLI fallback → static analysis
- [ ] LiveOps: 12-week calendar + EventManager + LimitedTimePass + WeeklyChallenge

**Content Creation:**
- [ ] `/youtube/analyze` → metadata + viral score + title/thumbanail/hooks
- [ ] `/youtube/outliers` → niche search → outlier detection + replication strategy
- [ ] `/viral/titles` → 10 frameworks → CTR prediction + power words
- [ ] `/viral/thumbnails` → 5 concepts with layout/text/color/emotion/face/CTR
- [ ] `/broll/search` → LLM contextual query → Pexels/Pixabay/Coverr download
- [ ] `/broll/suggest` → script → timestamped B-roll queries + clip matches
- [ ] `/narrative/generate` → QuestGraph + DialogueTrees → 4-platform runtime files
- [ ] QuestGraph: DAG validation + prerequisites + rewards + branching
- [ ] Dialogue: choices with conditions/effects + auto-advance + portrait/sound keys

---

### **CC4: GODOT + MCP + LEARNING + INFRASTRUCTURE**
| Subagent | Focus | Key Files to Debug |
|----------|-------|-------------------|
| **CC4-SA1** | Godot Pipeline + MCP System | `core/godot_generator.py`, `godot_shader_generator.py`, `godot_export_presets.py`, `godot_test_driver.py`, `tscn_parser.py`, `godot_dialogue_templates.py`, `core/mcp_registry.py`, `mcp_tool_bridge.py`, `mcp_config.py`, `routes/godot.py`, `routes/mcp.py` |
| **CC4-SA2** | Learning + Licensing + Payments + Ops | `core/skill_harvester.py`, `skill_registry.py`, `skill_injector.py`, `core/license_system.py`, `license_validator.py`, `license_verifier.py`, `routes/skills.py`, `routes/activation.py`, `routes/payments.py`, `routes/payments_admin.py`, `routes/setup_wizard_web.py`, `core/startup_integration.py`, `core/setup_config.py` |

**Test Matrix:**

**Godot 4 Pipeline:**
- [ ] Generator: 12 genres → full project (scenes, scripts, autoloads, resources)
- [ ] Shader generator: genre-appropriate (water, grass, CRT, pixel, outline, glow)
- [ ] Export presets: Windows/Linux/macOS/Web/Android/iOS + debug/release
- [ ] Test driver: headless `--check-only` + GUT unit tests + scene launch verification
- [ ] TSCN parser: scene tree → node properties → script attachments → signals
- [ ] Dialogue templates: DialogueManager + QuestManager + UI scenes (DialogueBox, QuestLog)

**MCP System:**
- [ ] Registry: `data/prosper_mcp_servers.json` → connect/disconnect/list tools
- [ ] Tool bridge: LLM tool-calling loop (8 rounds max) with OpenAI function format
- [ ] Server configs: fetch, filesystem, git, sqlite, postgres, redis, puppeteer
- [ ] `/mcp/servers` CRUD + `/mcp/call` tool invocation + `/mcp/tools` listing

**Learning & Skills:**
- [ ] Skill harvester: extracts patterns from successful builds → stores in registry
- [ ] Skill injector: prepends relevant skills to architect/builder prompts
- [ ] Registry: `core/skill_registry.py` CRUD + tagging + embedding search

**Licensing & Payments:**
- [ ] License validator: offline-first + 72h re-check + hardware fingerprint
- [ ] Payments: Stripe (global) + Paystack (Nigeria) webhooks + subscription management
- [ ] Admin dashboard: revenue metrics + customer lookup + refund processing
- [ ] Setup wizard: first-run → license → env keys → service health → UI build

**Operations:**
- [ ] Startup sequence: license → env → DB migrations → memory connect → MCP → workers
- [ ] Rate limiting: 120/min per IP + secret auth + audit logging
- [ ] Deadlock detector: wait-for graph + victim selection + event emission
- [ ] Fault isolator: staging merge → successful stages only → rollback snapshots
- [ ] Celery worker: broker/result backend + task timeout + concurrency=2

---

## 🔬 DEBUG EXECUTION STRATEGY

### Phase 1: Static Analysis (Parallel across all 8 subagents)
```bash
# Each subagent runs on their assigned files:
python -m py_compile <assigned_files>
ruff check <assigned_files>
mypy --strict <assigned_files>  # where type hints exist
```

### Phase 2: Unit Test Suite (Per subsystem)
```bash
# Core
pytest artifacts/prosper-backend/tests/test_core*.py -v

# Game Dev
pytest artifacts/prosper-backend/tests/test_game*.py -v

# Roblox
pytest artifacts/prosper-backend/tests/test_roblox*.py -v

# Godot
pytest artifacts/prosper-backend/tests/test_godot*.py -v

# Memory
pytest artifacts/prosper-backend/tests/test_memory*.py -v
```

### Phase 3: Integration Test Scenarios (End-to-End)
| Scenario | Endpoint Chain | Expected Outcome |
|----------|----------------|------------------|
| **New Game Build** | `POST /game/build` → poll `/game/build/{id}` → `GET /game/build/{id}/download` | Playable zip for target platform |
| **MMO Build** | `POST /game/mmo-conductor/start` → poll `/game/mmo-conductor/{id}/status` → download | Full microservice ZIP + docker-compose |
| **Roblox Publish** | `POST /roblox/build` (with universe_id) → poll → `GET /roblox/experiences/{id}` | Live on Roblox platform |
| **GDD Ingest** | `POST /upload-gdd` → `GET /memory/gdds` → `POST /game/ingest-gdd` → build | Structured spec → game build |
| **Narrative** | `POST /narrative/generate` → `GET /narrative/genres` → runtime files | QuestGraph + DialogueTrees in 4 formats |
| **Content** | `POST /viral/script` → `POST /broll/suggest` → `POST /youtube/analyze` | Script + B-roll clips + viral analysis |
| **Learning Loop** | Build → `POST /skills/harvest` → next build uses injected skills | Measurable quality improvement |
| **License Check** | Start without license → `/setup` → activate → full access | Graceful degradation → full features |

### Phase 4: Load & Chaos Testing
```bash
# Concurrent builds (4 CC instances simulating load)
for i in {1..20}; do
  curl -X POST /game/build -d '{"description":"test game '$i'"}' &
done
wait

# LLM fallback chain stress
# Disable each provider sequentially, verify fallback works

# Memory pressure
# Fill WorkingMemory to 10k keys, verify eviction + crystal hooks work
# Fill VectorStore to 100k vectors, verify HNSW search < 100ms

# Redis/Postgres failure simulation
# Kill Redis → verify in-memory fallback for Layer 2
# Kill Postgres → verify graceful degradation (SQLite fallback)
```

### Phase 5: Real-World Validation (Manual)
| Test | Method | Pass Criteria |
|------|--------|---------------|
| **Roblox Studio Import** | Download zip → File → Open → Rojo sync | All scripts in correct services |
| **Godot Export** | Run exported .exe/.apk/.html | Game launches, no missing resources |
| **Phaser Dev Server** | `npm run dev` in stitched dir | Canvas renders, input works |
| **Pygame Run** | `python main.py` | 60fps, no import errors |
| **Unity Build** | Open in Unity → Build & Run | Player builds, runs |
| **Discord/Telegram Notifs** | Trigger crystal creation → check channel | Formatted message arrives |
| **Payment Flow** | Stripe test card → `/payments/checkout` → webhook | Subscription created in DB |
| **MCP Tool Call** | `POST /mcp/call` with filesystem tool | File read/write succeeds |

---

## 📊 SUCCESS METRICS

| Metric | Target | Measurement |
|--------|--------|-------------|
| **API Import Success** | 100% | All 50+ route modules load without error |
| **Health Endpoint** | Healthy | SQLite + Redis + ≥1 LLM key |
| **LLM Fallback Chain** | 6/6 providers | Sequential failure → next succeeds |
| **Game Build Success Rate** | ≥90% | 6 platforms × 17 genres |
| **Roblox Upload Success** | 100% | Valid .rbxl → published experience |
| **Godot Export** | 7/7 platforms | All export presets produce runnable |
| **Memory Trilogy** | All 3 layers | Store/retrieve/query < 100ms |
| **Crystallizer Quality** | 0 hallucinations | Guard + ranker + contradiction = 0 |
| **Content Pipeline** | 5/5 endpoints | YouTube/Viral/B-roll/Thumbnail/Hooks |
| **Narrative Runtime** | 4/4 platforms | Godot/Roblox/Phaser/Pygame files valid |
| **License Enforcement** | 100% | Expired → blocked, valid → full access |
| **Payment Webhooks** | 100% | Stripe/Paystack → DB consistency |
| **MCP Tool Calls** | 5/5 servers | Tool invocation → correct result |
| **Setup Wizard** | 5 min | Fresh → licensed → built → running |

---

## 🚀 EXECUTION COMMAND

```bash
# Launch all 8 subagents in parallel
# Each subagent gets their assigned file subset and test matrix

# CC1-SA1: Core API + Routes
# CC1-SA2: Memory Systems
# CC2-SA1: Game Pipeline (Single)
# CC2-SA2: MMO Conductor
# CC3-SA1: Roblox + Monetization
# CC3-SA2: Content + Narrative
# CC4-SA1: Godot + MCP
# CC4-SA2: Learning + License + Payments + Ops

# Shared: docker-compose up -d postgres redis
# Shared: cd artifacts/prosper-backend && source venv/bin/activate
# Shared: export PROSPER_DEV_MODE=true PROSPER_SECRET_KEY=dev-secret
```

---

## 📝 DELIVERABLES PER SUBAGENT

Each subagent produces:
1. **`DEBUG_REPORT_<CC#>_<SA#>.md`** — Findings, errors, fixes applied
2. **`TEST_RESULTS_<CC#>_<SA#>.json`** — Pass/fail matrix with timestamps
3. **`FIXES_APPLIED_<CC#>_<SA#>.patch`** — Git-ready patches for any fixes
4. **`REGRESSION_TESTS_<CC#>_<SA#>.py`** — New tests to prevent regression

**Final Aggregation:** `PROSPER_FULL_DEBUG_REPORT.md` with executive summary + all sub-reports + release readiness verdict.

---

This plan covers **every endpoint, every subsystem, every platform, every integration** in Prosper. The 8 subagents work in parallel on orthogonal slices, with clear ownership boundaries and measurable success criteria.