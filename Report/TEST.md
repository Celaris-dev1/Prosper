# Prosper v5.5 — Claude Code Test Plan
**Version:** 5.5.0  
**Date:** 2026-07-20  
**Method:** 4 Claude Code instances (CC1–CC4) using UltraCode mode, max 5 subagents each  
**Coverage target:** Core systems end-to-end, not unit tests — behavioral verification

---

## Instance Assignment Overview

| Instance | Domain | Subagents | Priority |
|----------|--------|-----------|----------|
| CC1 | Core Agent — Chat, Research, Search, Node.js Agent, Memory persistence | 5 | P0 |
| CC2 | Learning & Intelligence — Skills, Vector/Graph store, Knowledge Crystals, Upstash Redis, Code-gen integration | 5 | P0 |
| CC3 | Game Pipeline A — Full game runs (Phaser/Pygame/Godot), GDD pipeline, Celaris GDD rebuild | 5 | P0 |
| CC4 | Game Pipeline B — Scale GDD tests (micro/medium/large MMO), Asset router, Conductor conflict check | 5 | P0 |

---

## CC1 — Core Agent Systems

**Scope:** `/chat`, `/search`, `/analyze`, `/run`, Node.js WebSocket agent, and verifying that all outputs are persisted to the 5-layer memory system.

### Subagent breakdown

**SA1 — Chat endpoint (`/chat`)**
- Send 10 sequential messages with increasing complexity: greeting → factual Q → code request → multi-turn reasoning → system introspection
- Verify: responses are coherent, LLM provider fallback chain fires correctly (Groq → Anthropic → Google → OpenRouter), SSE stream emits tokens live
- Verify: each exchange is written to Layer 1 (Sensory RAM) and promoted to Layer 2 (Working/Redis) within the same session
- Check: `PROSPER_DEV_MODE` must NOT bypass auth if SECRET is missing — flag if it does

**SA2 — Research & Analyze (`/analyze`, `/search`)**
- Submit 3 research queries: one factual (e.g., "Godot 4 multiplayer architecture"), one creative ("design a rogue-lite economy"), one invalid/garbage input
- Verify: `search_planner` fires, web results are retrieved and ranked via `source_ranker.py`
- Verify: results are chunked (8k tokens) and pushed to `/learn` → semantic store
- Verify: a follow-up `/search` for the same topic returns the cached result from vector store (cosine > 0.25 threshold)
- Check: garbage input returns a graceful error, not a 500

**SA3 — Autonomous `/run` goal runner**
- Submit goal: `"Build a simple to-do list app in Phaser"`
- Watch SSE stream: verify phases decompose as [Research → Design → Build → Test]
- Verify: each phase emits `task.started` / `task.completed` events on SSE
- Verify: checkpoints are saved to memory after each phase (`cognitive_checkpoint.save`)
- Verify: loop detection and stagnation guard fire if the same sub-task is repeated (inject a mock loop)
- Check: SQL injection guard — `autonomous.py` lines 192–213 use string interpolation; verify parameterized queries are present or flag as CRITICAL

**SA4 — Node.js WebSocket agent (`server/` in Celaris, `ws://localhost:3002`)**
- Start the Node.js server from Celaris v1
- Connect a test WebSocket client
- Send: player join, movement, combat, disconnect events
- Verify: `world.js` processes state changes, `persistence.js` writes to disk, `auth.js` validates JWT
- Verify: server does not crash on malformed JSON input
- Check: WebSocket `/status/stream` on the Prosper backend — confirm auth header is checked before streaming (flag if unauthenticated clients can read SSE)

**SA5 — Memory persistence end-to-end**
- After all SA1–SA4 runs, query `/memory/inspect` and `/search` against every topic tested
- Verify: Layer 1 → Layer 2 promotion happened (Redis key present)
- Verify: Layer 3 (SQLite Deep) has durable records
- Verify: semantic store has at least one crystal per research query
- Verify: graph store has entity relationships from the Phaser goal run (e.g., "Phaser" → "to-do app" → "scaffold")
- Run temporal ranker: confirm older entries score lower than recent ones
- Check: `decay_cron.py` runs without error; `forget.py` does not delete entries under 24h old

### CC1 Pass Criteria
- All 5 subagents complete without unhandled exceptions
- Memory layers 1–3 show writes for every operation
- Vector + graph store both populated after research + goal run
- SSE stream emits events for every phase
- SQL injection issue flagged or fixed
- WebSocket auth gap flagged or fixed

---

## CC2 — Learning & Intelligence Systems

**Scope:** `crystallizer.py`, `skill_registry.py`, `skill_injector.py`, `vector_store.py`, `graph_store.py`, `semantic.py`, Upstash Redis reindexing, and verifying that learned knowledge actually propagates into code generation and build outputs.

### Subagent breakdown

**SA1 — Knowledge crystal formation (`crystallizer.py`)**
- Trigger `/learn` with 5 different documents: a code snippet, a game design doc paragraph, a Wikipedia-style paragraph, a JSON schema, and a natural-language how-to
- Verify: each produces a knowledge crystal with `type`, `content`, `embedding`, and `source` fields
- Verify: duplicate content does not create a duplicate crystal (deduplication check)
- Verify: `contradiction_resolver.py` fires when two crystals contain conflicting facts and resolves correctly
- Check: crystals are indexed in the vector store and reachable via cosine similarity search

**SA2 — Upstash Redis reindex pipeline**
- Confirm Upstash Redis REST connection (`layer2.py`) is live
- Populate Layer 2 with 20 working memory entries via `/learn`
- Trigger a manual reindex (or simulate the cron) — verify all 20 entries are re-vectorized and pushed to vector store
- Verify: a cold-start (empty Layer 1) can reconstruct working context from Redis alone
- Check: `decay_cron.py` decays entries older than threshold; entries under TTL survive intact
- Check: Redis key format is consistent (no whitespace/slash issues noted in storage API)

**SA3 — Vector & Graph store integrity**
- Query `vector_store.py` directly: verify embeddings are stored with correct dimensions, metadata preserved
- Query `graph_store.py`: verify entity nodes + relation edges are created from crystal formation
- Run graph traversal at depth=1 from a known entity (e.g., "Phaser") — verify related nodes are returned
- Verify: `retrieval.py` fuses vector similarity + graph traversal + cross-encoder rerank into a single ranked result set
- Verify: `scorer.py` weights recent hits higher than stale ones (`temporal_ranker.py` integration)
- Check: vector store handles 100 simultaneous similarity queries without timeout

**SA4 — Skill learning & injection**
- Register a new skill via `skill_registry.py`: "Generate a Godot 4 state machine"
- Inject it via `skill_injector.py` into the active context
- Submit a goal that should trigger the skill: "Build a character controller with states"
- Verify: the injected skill's prompt template appears in the LLM call for the relevant sub-task
- Verify: `scope_router.py` routes the goal to the correct skill rather than the generic code generator
- Check: a skill with a conflicting name does not silently overwrite the existing one — verify error or versioning

**SA5 — Knowledge → Code-gen integration**
- Learn a specific Godot coding pattern (e.g., "always use @export for inspector-visible vars")
- Immediately trigger a code generation task for a Godot script
- Verify: the generated GDScript contains `@export` annotations — confirming learned knowledge propagated into the code-gen prompt context
- Learn a bug pattern (e.g., "avoid `set_process(true)` in `_ready()` for performance")
- Generate another script and verify the bug pattern is NOT present
- Check: if memory retrieval returns zero results, code-gen falls back gracefully to base prompting (no crash)

### CC2 Pass Criteria
- All crystal types form correctly and are deduplicatable
- Upstash Redis reindex round-trips without data loss
- Vector + graph store traversal returns correct ranked results
- Skill injection demonstrably changes LLM prompt content
- Learned knowledge appears in generated code output
- No crashes on empty retrieval or Redis connection timeout

---

## CC3 — Game Pipeline A: Core Runs + Celaris GDD

**Scope:** Full game pipeline smoke tests across all platforms, the Celaris GDD rebuild, repeat-run consistency, and MMO stitcher verification.

### Subagent breakdown

**SA1 — Full game pipeline smoke test (Phaser + Pygame)**
- Submit goal: `"Build a Flappy Bird clone in Phaser"` — minimum viable scope
- Verify complete pipeline: GDD ingestion → Decomposition → Scaffold → Verify → Test
- Confirm `builder.py` produces a scaffolded project structure (HTML, JS, asset folders)
- Confirm `verifier.py` runs and returns a pass/fail with specific error list
- Run the output in a headless browser or Node environment — confirm it launches without crash
- Repeat with Pygame: `"Build a Snake game in Pygame"` — verify Python scaffold, requirements.txt, entry point

**SA2 — GDD pipeline with Celaris GDD**
- Locate `Celaris(1).TXT` in the Prosper working directory
- Ingest via `/upload-gdd` — verify chunking, MIME validation, path traversal protection
- Confirm: GDD is chunked at 8k tokens and each chunk sent to `/learn`
- Trigger `gdd_ingestor.py` → `game_architect.py` → full architectural spec generation
- Verify: spec includes all Celaris systems — nation, combat, market, inventory, multiplayer backend
- Trigger `game_conductor_mmo.py` → generate Godot project matching Celaris v1 structure
- Compare generated output to the actual `celaris-v1` source: structural alignment on at minimum 3 major systems (combat, market, nation)
- Flag any system the conductor fails to generate or generates incorrectly

**SA3 — Godot + MMO stitcher**
- Run a Godot-specific project through `godot_generator.py` — verify GDScript output, scene structure, project.godot file
- Pass the same project through `game_stitcher_mmo.py` — verify subsystems are assembled without file conflicts
- Run `narrative_generator.py` standalone on the Celaris GDD — verify quest graph (`narrative_quest_graph.py`) is non-empty and internally consistent
- Verify: `js_service_generator.py` produces valid Node.js service files for the multiplayer backend layer

**SA4 — Conductor conflict check**
- Initialize both `game_conductor_v551.py` and `game_conductor_mmo.py` against the same project
- Verify: only one conductor claims ownership — no duplicate file writes, no conflicting state
- Identify the routing logic that selects between conductors and confirm it fires correctly based on project scope (single-player vs MMO)
- Flag if both conductors write to the same output path

**SA5 — Repeat run consistency**
- Run the Flappy Bird (Phaser) pipeline 3 times in a row
- Verify: output is deterministic or within acceptable variance (same file structure, same system names each run)
- Run the Celaris GDD pipeline a second time — verify incremental build (if implemented) skips already-generated files rather than regenerating from scratch
- Log wall time per run; flag if run 2 is slower than run 1 (suggests missing caching)

### CC3 Pass Criteria
- Phaser + Pygame pipelines produce runnable scaffolds
- Celaris GDD ingests and generates a structurally comparable project to `celaris-v1`
- MMO stitcher assembles subsystems without file conflicts
- Conductor routing verified — no dual-conductor collision
- Multi-run output is consistent and faster on second run

---

## CC4 — Game Pipeline B: Scale Tests + Asset Router

**Scope:** GDD scale stress tests (micro → large MMO), asset router verification (real downloads from free asset sites), and security audit of the critical issues flagged in the architecture report.

### Subagent breakdown

**SA1 — GDD scale test A: Micro**
- Prompt: `"A 2D top-down dungeon crawler with 3 rooms, 1 enemy type, no save system"`
- Expected: Fast scaffold in Phaser or Pygame, < 5 min pipeline, working entry point
- Verify: all pipeline phases fire — no phase is skipped for a small GDD
- Time the run; flag if > 5 minutes for this scope

**SA2 — GDD scale test B: Medium**
- Prompt: `"A multiplayer racing game in Phaser with 4 players, power-ups, 3 tracks, and a lobby system"`
- Expected: Full scaffold with lobby, race loop, power-up system — verify all named systems exist in output files
- Verify: `narrative_generator.py` does NOT fire for a non-RPG scope (scope router check)
- Time the run; note which modules fired

**SA3 — GDD scale test C: Large MMO**
- Prompt: `"An open-world MMO in Godot with faction wars, procedural terrain, a player economy with supply and demand, crafting, guild system, and a 3-tier server architecture"`
- Expected: MMO conductor fires (`game_conductor_mmo.py`), backend generator fires (`mmo_backend_generator.py`), narrative generator fires — verify all 6 named systems have scaffold files
- Verify: `mmo_backend_generator.py` produces a 3-tier server structure (game server, relay, DB layer)
- Flag any of the 6 systems missing from output; note wall time

**SA4 — Asset router: free asset site downloads**
- Trigger `game_assets.py` for 3 asset types: a 3D character model, background music (looping), and a SFX (sword hit)
- Verify: the agent navigates to at least one known free asset site (OpenGameArt.org, Kenney.nl, Freesound.org, or Mixamo) — not a placeholder path
- Verify: downloaded assets land in the correct scaffold directory (`assets/models/`, `assets/audio/sfx/`)
- Verify: `stable_audio_client.py` is invoked for audio generation if external download fails
- Verify: asset metadata (license, source URL, file type) is stored in memory
- Check: the router does NOT hallucinate asset URLs — every downloaded file must actually exist on disk after the call

**SA5 — Security audit (critical issues from architecture report §7)**
- `main.py:362` — verify `PROSPER_SECRET_KEY` is loaded from env, not hardcoded
- `autonomous.py` lines 192–213 — confirm parameterized queries; flag as **BLOCKER** if string interpolation present
- `/upload-gdd` — upload a `.exe` renamed `.txt`, a 500MB file, and a path traversal payload (`../../etc/passwd`); all must be rejected cleanly
- `/status/stream` SSE — attempt unauthenticated connection; must return 401 or close immediately
- `PROSPER_DEV_MODE` — verify it requires both the flag AND a valid secret; flag alone must not bypass auth
- Duplicate `game_router` import (`main.py` lines 458–460) — confirm resolved or flag
- Rate limit: hammer `/chat` at 200 req/min — verify 429 fires at 121+

### CC4 Pass Criteria
- All 3 GDD scale tests complete without fatal crash
- Large MMO test produces all 6 named system scaffolds
- Asset router downloads real files from at least one free asset site; no hallucinated URLs
- All 5 critical security issues confirmed fixed or flagged with reproduction steps
- Rate limit verified functional

---

## CC4 — Backup, Security & Cross-Cutting

**Scope:** Standby for any CC1–CC3 failures, plus dedicated security audit pass against the critical issues flagged in the architecture report, and SSE/auth verification.

### Subagent breakdown

**SA1 — Critical security audit (from architecture report §7)**
- `main.py:362` — verify `PROSPER_SECRET_KEY` is loaded from env, not hardcoded
- `autonomous.py` lines 192–213 — confirm parameterized queries (flag as BLOCKER if string interpolation present)
- `/upload-gdd` — test MIME validation: upload a `.exe` renamed to `.txt`, a 500MB file, and a path traversal payload (`../../etc/passwd`). All must be rejected cleanly
- `/status/stream` SSE — attempt unauthenticated connection; must return 401 or close immediately
- `PROSPER_DEV_MODE` — verify it requires both the flag AND a valid secret in production mode; pure flag alone must not bypass auth

**SA2 — High-priority issues**
- `main.py` monolith: confirm `game_router` is not imported twice (lines 458–460) — if duplicate, flag and patch
- DB migration: verify `create_all` does not silently drop columns on schema change — test by adding a field and restarting
- `autonomous.py` 660 lines: flag for split into `planner.py` / `executor.py` / `checkpoint.py` — produce a refactor plan if not already split
- Rate limit: hammer `/chat` at 200 requests/min — verify 429 fires at 121+

**SA3 — CC1 Backup**
- If CC1 reports any failure in chat, search, or memory persistence: re-run the specific failing test with fresh context
- Independently verify Layer 2 → Layer 3 promotion by querying SQLite directly
- Cross-check: do SSE events from `/run` match the checkpoint records in memory?

**SA4 — CC2 Backup**
- If CC2 reports crystal formation or Redis reindex failure: re-run with debug logging enabled
- Independently query the vector store via raw SQL and compare to API response
- Verify `scorer.py` output makes sense: is the top result actually the most relevant for the query used?

**SA5 — CC3 Backup + Integration check**
- If CC3 reports any game pipeline failure: isolate whether the failure is in GDD ingestion, architect, conductor, or verifier — run each module independently
- Verify that a game built by CC3 can be found and inspected via `/inspect` endpoint
- Confirm that assets downloaded by CC3's asset router are referenced in the generated game files (not orphaned)

### CC4 Pass Criteria
- All 5 critical security issues are either confirmed fixed or flagged with reproduction steps
- Duplicate router import resolved
- Rate limit verified functional
- All CC1–CC3 backup tasks completed where needed
- Final integration check: one full game pipeline (GDD → scaffold → verify → asset download) traced end-to-end with every module confirmed firing

---

## Execution Order

```
T+0:00   CC1, CC2, CC3 start in parallel
T+0:00   CC4 starts security audit (SA1, SA2) independently

T+??     CC1 completes → signals CC4 SA3 to validate memory
T+??     CC2 completes → signals CC4 SA4 to cross-check vector store
T+??     CC3 completes → signals CC4 SA5 for integration trace

T+final  All instances report → compile unified results
```

---

## Output Format for Each Instance

Each CC instance should produce a report section with:

```
## [CC#] Results

### PASS ✅ / FAIL ❌ / WARN ⚠️ per subagent

SA1: [status] — [1-line summary]
SA2: [status] — [1-line summary]
...

### Critical Findings
- [BLOCKER] ...
- [WARN] ...

### Timing
- Total wall time: Xm Ys
- Slowest subagent: SA# (Xs)
```

---

## Known Pre-Test Issues (from Architecture Report)

These are expected to be found — the test validates whether they are present or already resolved:

| # | Issue | Severity | CC Responsible |
|---|-------|----------|----------------|
| SQL injection `autonomous.py` 192–213 | 🔴 BLOCKER | CC1-SA3, CC4-SA1 |
| No MIME validation on `/upload-gdd` | 🔴 BLOCKER | CC4-SA1 |
| Unauthenticated SSE `/status/stream` | 🔴 HIGH | CC1-SA4, CC4-SA1 |
| `PROSPER_DEV_MODE` auth bypass | 🔴 HIGH | CC4-SA1 |
| Hardcoded `PROSPER_SECRET_KEY` | 🔴 HIGH | CC4-SA1 |
| Duplicate `game_router` import | 🟡 MEDIUM | CC4-SA2 |
| `game_architect.py` 95KB monolith | 🟡 LOW | CC4-SA2 |
| No DB migrations (Alembic) | 🟠 HIGH | CC4-SA2 |

---

## Files Referenced

- Architecture source: `ARCHITECTURE_REPORT.md`
- Celaris source: `celaris-v1/` (generated by Prosper 3.4)
- GDD input: `Celaris(1).TXT` (locate in Prosper working dir)
- Backend: `artifacts/prosper-backend/`
- Frontend: `artifacts/prosper-backend/prosper-ui-src/artifacts/prosper-ui/`
- UltraCode config: use max context, 5 subagents per instance, no token truncation on game files

---

*Generated from ARCHITECTURE_REPORT.md v5.5.0 — 2026-07-20*
