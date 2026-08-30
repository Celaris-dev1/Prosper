# Prosper v1 — Full Test Plan
## Every surface, every backend system, and the game-build matrix (5 games × category, 5 sizes)

---

## How this document is organized

Three layers, run in this order:

1. **System-level tests** — the 7 pages and their backend systems, tested cold, one at a time
2. **The game-build matrix** — the actual product proof. 5 games per genre category, spread across all 5 tiers, across all supported platforms
3. **Cross-cutting tests** — things that only surface when multiple systems interact (memory feeding a build, asset router under load, Gate escalation during a real multi-hour build)

This is written to be run by a human, not an AI instance — per the launch plan, no CC or AI pass can substitute for this. Where a check can be scripted, it's noted, but a human should still watch it happen at least once.

---

# Part 1 — System-Level Tests (7 pages + Foreman)

## 1.1 Chat

- [ ] Send a simple message, confirm a coherent response with no errors in console
- [ ] Send a message referencing a file/project, confirm it can see relevant context
- [ ] Confirm model switching (if exposed here) actually changes which model responds
- [ ] Long conversation (20+ turns) — confirm no context loss or degradation
- [ ] Close and reopen — confirm chat history persists

## 1.2 Conductor (Game + Code tabs)

- [ ] Submit a real spec via UI, not curl — confirm job starts and job_id returned
- [ ] Poll status view — confirm live updates as units move PENDING → BUILDING → AWAITING_REVIEW → APPROVED
- [ ] Confirm a `VerificationRecord` is visible/inspectable per unit from the UI, not just in the DB
- [ ] Force an L1 failure (bad spec) — confirm the UI shows the patch loop happening, not just a spinner
- [ ] Confirm Code tab shows the actual generated files, browsable, not just a flat list
- [ ] Cancel a running build mid-way — confirm it actually stops and doesn't zombie-run in the background
- [ ] Download the finished ZIP from this page — confirm the file is complete and non-corrupt

## 1.3 Research

- [ ] Submit a query via `/search`, confirm real results return (not cached/stale)
- [ ] Submit a query with `depth: deep` and `synthesize: true` — confirm synthesis actually happens, not just raw search results
- [ ] Confirm results are genuinely fresh (ask about something time-sensitive, verify date accuracy)
- [ ] Confirm copyright discipline — no full-paragraph reproduction of source content in results

## 1.4 Memory

- [ ] `/memory/stats` — confirm all five memory layers report real numbers, not zeros/nulls
- [ ] `/memory/crystals` — paginated browse, confirm crystal scores look sane (not all identical, not all zero)
- [ ] `/memory/crystals/{id}/related` — pick a real crystal, confirm nearest-neighbor results are actually topically related, not random
- [ ] `/memory/graph/subgraph?entity=X` — confirm the graph returns a real subgraph for a known entity, not empty
- [ ] `/memory/contradictions` — deliberately create two conflicting facts via Learn, confirm this endpoint actually flags the contradiction
- [ ] Resolve a contradiction via the UI, confirm `/memory/contradictions` no longer lists it
- [ ] Pin a crystal, confirm `/memory/forget/stats` reflects it as protected from eviction
- [ ] **The open question from the launch plan**: build a game, then inspect whether the build prompt for a related future build actually pulled from memory. This is the single most important memory test — everything above proves memory works in isolation, this proves it's connected to the product.

## 1.5 Settings

- [ ] Change a setting, confirm it persists across a restart
- [ ] Confirm API keys entered here are actually used (not silently ignored) by making a call that depends on one

## 1.6 LLM Providers

- [ ] Add a provider key (Devstral, Nemotron, DeepSeek, etc.) — confirm it validates the key for real, not just format-checks it
- [ ] Set a preferred model per provider — confirm a subsequent conductor build actually uses that model (check the real API call, not the config file — config can be stale)
- [ ] Remove a provider — confirm dependent features fail gracefully, not silently
- [ ] Confirm the judge-model-differs-from-builder-model rule (from the verifier redesign) is respected when multiple providers are configured

## 1.7 Files

- [ ] Browse output from a completed build, confirm all files listed actually exist on disk
- [ ] **In-browser player — Godot**: click play on a Godot-built game, confirm it actually loads and is playable in-browser (WASM export)
- [ ] **In-browser player — Phaser**: same, confirm playable in-browser
- [ ] **Roblox — one-click publish**: confirm this actually publishes to Roblox Open Cloud and the place is genuinely playable in Roblox client afterward
- [ ] **Pygame**: confirm the download-only path is clear in the UI (not a broken "play" button promising something that doesn't work)
- [ ] Download a ZIP, extract locally, confirm it runs outside Prosper entirely (the real portability test)

## 1.8 Foreman (Gate approvals + Autonomous runs)

- [ ] Force a unit to exhaust its patch budget, confirm it appears in Foreman as AWAITING_REVIEW
- [ ] Approve it via UI with `human_override=True` — confirm the audit log records who/when/why, per the verifier redesign spec
- [ ] Reject a unit — confirm it actually routes back to READY for replay, not stuck
- [ ] Submit an autonomous `/run` goal via UI, confirm live step-by-step log streams correctly
- [ ] Confirm `/run/jobs` history persists and is browsable after the run completes
- [ ] Run two autonomous jobs concurrently, confirm no cross-contamination of logs/state between them

---

# Part 2 — The Game-Build Matrix
## 5 games per category, spread across tiers 0–4 and platforms, using real specs — not the same spec five times with names swapped

**Rule for this section: every game must be a genuinely different spec.** Five reskinned Flappy Birds prove nothing. Vary mechanics, scope, and where possible platform, within each category.

### Category A — Platformer (5 games)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| A1 | Single-screen jam platformer, 1 enemy type, no save | 0 | Phaser | Fast path, no patch loop needed |
| A2 | Multi-level platformer, checkpoints, 3 enemy types, save/load | 1 | Godot | L2 sandbox + save/reload golden-path |
| A3 | Metroidvania-lite, ability gating, map, 5+ rooms | 1-2 | Godot | Larger unit count, backtracking logic |
| A4 | Co-op 2-player platformer, shared server state | 2 | Godot + backend | L3 cross-service, multiplayer scaffold |
| A5 | Roblox obby-style platformer with leaderboard | 1 | Roblox | Roblox-specific verifier pipeline, DataStore |

### Category B — Shooter (5 games)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| B1 | Top-down arcade shooter, wave-based, jam scope | 0 | Phaser | Fast path |
| B2 | Bullet-hell with pattern-based enemies | 1 | Godot | L4 genre script (shooter), tight collision logic |
| B3 | Twin-stick shooter with upgrades/loot | 1-2 | Godot | Numeric table round-trip (damage, upgrades) |
| B4 | Roblox FPS with team-based combat | 2 | Roblox | Roblox anti-cheat checks, team logic |
| B5 | Co-op horde shooter, 2+ services (game server + matchmaking) | 3 | Godot + backend | L3 cross-service, real multi-service split |

### Category C — RPG (5 games)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| C1 | Single-room dialogue-driven jam RPG | 0 | Phaser | Dialogue domain, minimal scope |
| C2 | Turn-based combat RPG, inventory, leveling | 1 | Godot | Combat + inventory domains together |
| C3 | Action RPG with skill tree, crafting | 2 | Godot | Fitting domain (module/skill slots), larger numeric tables |
| C4 | Roblox RPG with persistent player data | 2 | Roblox | DataStore persistence, Roblox economy |
| C5 | Multiplayer RPG with guilds, shared world server | 3 | Godot + backend | Guilds + nations domains, L3 multi-service |

### Category D — RTS (5 games)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| D1 | Minimal 1v1 RTS, 3 unit types, jam scope | 1 | Godot | All 10 mandatory RTS units still required — confirm this holds even at small scope |
| D2 | RTS with fog of war, resource gathering | 1-2 | Godot | L4 RTS genre script (fog, gather, build cycle) |
| D3 | RTS with tech tree, 2 factions | 2 | Godot | Tech tree depth verification |
| D4 | RTS with AI opponent, pathfinding at scale | 2 | Godot | Pathfinding verifier, deterministic pathfinding check |
| D5 | Multiplayer RTS, dedicated server, 4 players | 3 | Godot + backend | L3 cross-service, ai_opponent_service ↔ unit_registry_service boundary |

### Category E — Open World (5 games)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| E1 | Small open area, no chunking, jam scope | 1 | Godot | Baseline, confirm open_world domain doesn't over-trigger at small scope |
| E2 | Chunked world, 2 biomes, POI discovery | 2 | Godot | L4 open world genre script (chunk load/unload, biome transitions) |
| E3 | Survival open world, crafting + hunger + building | 2-3 | Godot | Multiple domains stacked (open_world + fitting + economy) |
| E4 | Roblox open world with streaming terrain | 2 | Roblox | Roblox-specific chunk/streaming approach |
| E5 | Full MMO-scale open world (Celaris-adjacent, not Celaris itself) | 4 | Godot + backend | The real stress case below Celaris — multi-service, full L1-L4 |

### Category F — Tycoon / Economy (5 games)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| F1 | Single-building tycoon, jam scope | 0 | Phaser | Fast path, economy domain minimal |
| F2 | Multi-building tycoon with upgrades | 1 | Godot | Economy numeric tables, upgrade costs |
| F3 | Roblox tycoon, classic genre fit | 1 | Roblox | This genre is Roblox's bread-and-butter — must be excellent |
| F4 | Tycoon with market/trading between buildings | 2 | Godot | Economy domain depth, market simulation |
| F5 | Multiplayer tycoon with shared economy server | 2-3 | Godot + backend | Shared economic state across players, L3 |

### Category G — The Stress Ceiling (not 5 games — 1, deliberately)

| # | Game | Tier | Platform | What it stresses |
|---|---|---|---|---|
| G1 | **Celaris** — full spec, all 4 services, 53+ entities | 4 | Godot + 4 backend services | Everything. This is the pass/fail signal for the whole system. |

---

## What to check for every single game in the matrix (not just "did it build")

- [ ] Build completes without manual intervention (patch loop handles its own failures)
- [ ] Every APPROVED unit has a real `VerificationRecord` on disk
- [ ] The game actually opens and is playable — not just "files exist"
- [ ] Core mechanics described in the spec are actually present and functional (spot-check 3-5 specific claims from the spec against the running game)
- [ ] No crash on first 2 minutes of play
- [ ] Save/load works if the spec implies persistence
- [ ] For multiplayer/multi-service games: confirm the actual cross-service calls work, not just that services boot
- [ ] Time-to-complete recorded — build a table of tier vs actual wall-clock time, compare against the estimates in earlier planning docs
- [ ] Asset router hit rate recorded — what % of entities came from Kenney/OGA/itch vs generation, per game

**Total games in matrix: 31** (5 × 6 categories + 1 Celaris). This is deliberately more than "5 total" — 5 per category as requested, across 6 categories, plus the Celaris ceiling test.

---

# Part 3 — Cross-Cutting Tests

These only surface when systems interact — none of them are visible from testing any single page or single game in isolation.

## 3.1 Memory feeding builds (resolves the open question from the launch plan)

- [ ] Build game C2 (turn-based RPG). Note specific decisions the builder made (naming conventions, structure choices).
- [ ] Build game C3 (a related but different RPG) afterward.
- [ ] Inspect whether C3's build prompt or output shows any evidence of learning from C2 — consistent patterns, reused conventions, or explicit crystal retrieval in logs.
- [ ] If no evidence found: this confirms outcome (B) from the launch plan — memory is not yet wired to the conductor, and the hook needs to be built before this can be marked done.

## 3.2 Asset router under real load

- [ ] Run Celaris (G1) and count real Kenney/OGA/itch hits vs generation fallbacks
- [ ] Confirm `ASSET_CREDITS.md` is present and accurate in the final output
- [ ] Confirm no GPL or unknown-license assets slipped through across all 31 games in the matrix combined

## 3.3 Gate escalation during a real multi-hour build

- [ ] During G1 (Celaris), deliberately or naturally hit at least one Gate escalation
- [ ] Confirm the build doesn't stall waiting for approval — other independent units continue building in parallel
- [ ] Approve via Foreman, confirm the escalated unit resumes correctly and downstream units that depended on it unblock

## 3.4 Multi-provider model behavior under real conditions

- [ ] Across the 31-game matrix, confirm Devstral-built / Nemotron-judged (or equivalent) actually varies per unit as configured, not defaulting to one model for everything
- [ ] If a provider hits a rate limit or errors mid-build, confirm the system fails gracefully (retries, falls back, or clearly reports) rather than silently producing garbage

## 3.5 Human cold-test (from the launch plan, restated here for completeness)

- [ ] A person with zero prior context on Prosper picks 2-3 categories from the matrix above and attempts to build them through the UI alone, no guidance
- [ ] Record every point of confusion, every unexpected result, every "I didn't know that was possible"
- [ ] This is the test that validates everything above actually adds up to a usable product, not just a technically correct one

---

## Completion criteria for the full v1 test pass

1. All 7 pages + Foreman pass Part 1 in full
2. All 31 games in the matrix build, are playable, and have real `VerificationRecord`s — a single game failing doesn't block launch, but the failure must be understood and either fixed or explicitly scoped out with a known reason
3. The memory/conductor open question is resolved with real evidence (3.1), not assumption
4. Asset router and Gate behave correctly under real, not synthetic, load
5. The human cold-test (3.5) is completed and its findings are addressed
