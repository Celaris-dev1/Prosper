# Prosper — Full System Definition & Fix Roadmap
### Focus: Game Development Core

---

## Part 1 — What Prosper Is

Prosper is a self-hostable, subscription-licensed autonomous AI agent platform whose most developed vertical is end-to-end AI-driven game generation across five target platforms (Godot, Roblox, Phaser, Pygame, Unity), wrapped around a general-purpose "Think / Plan / Research / Act / Memory / Team" agent core, a separate video/content pipeline, and a commercial licensing + Stripe layer. It is not a single game generator — it is an operating environment with game development as its most technically ambitious, most differentiated, and least reliable subsystem.

### The Game Development Core

**Input → Understanding.**
A natural-language game description or a full Game Design Document (GDD, plain text or structured) goes into `gdd_parser.py`, which extracts a `GDDBuildSpec`: title, genre, platform, ship/unit classes, combat formulas, economy rules, server topology, player caps, tick rate. For MMO-scale specs specifically, `game_conductor_mmo.py` runs this as an async background job rather than a synchronous request, because full builds can take minutes.

**Genre and platform detection.**
`game_architect.py` runs keyword scoring first, then an LLM call to confirm or refine genre/platform selection across five supported targets: Godot/GDScript, Roblox/Luau, Phaser (web), Pygame, and Unity/C#.

**Parallel multi-system generation.**
For MMO-scale builds, five subsystems generate concurrently via `asyncio.gather`:

- **Backend** (`mmo_backend_generator.py`) — one FastAPI microservice per game server named in the spec, each with `main.py`, Pydantic `models.py`, an inter-service HTTP client, Dockerfile, and requirements.txt, generated via raw LLM calls.
- **UI plan** (`game_ui_architect.py`) — React/Zustand frontend architecture plan.
- **Godot project** (`godot_generator.py`) — actual `.tscn` scenes, `.gd` scripts, project structure for Godot 4.
- **Balance simulation** — Monte Carlo combat simulation across matchups (configurable, default 200 sims per matchup) to sanity-check damage/HP numbers before code generation locks them in.
- **Economy simulation** — multi-day, multi-agent economic progression sim (configurable days/player count) to catch runaway inflation or dead currencies before launch.

**Stitching.**
`game_stitcher_mmo.py` merges all five outputs into one deliverable ZIP with a manifest.

### Platform-Specific Depth

**Godot** — the most technically sophisticated integration. A live bidirectional WebSocket bridge (`ProsperDock.gd` plugin + `godot_command_dispatcher.py`) is designed to let Prosper open scenes, set properties, run scripts, simulate input, and screenshot the actual running editor. Paired with a four-layer verification pipeline (`game_verifier.py`): static lint → headless build → live launch → vision scoring of the rendered screenshot.

**Roblox** — economically sophisticated. Real Open Cloud API integration (`roblox_client.py`) for place upload, Monte Carlo revenue simulation, PPP-adjusted regional Robux pricing, DataStore architecture with retry/backoff and session-lock handling, cross-platform anti-cheat codegen. Lua/Luau code generation produces a correct Rojo project layout (`.lua` source + `default.project.json`).

**Other platforms** (Phaser, Pygame, Unity) receive genre-aware template-based codegen but lack the live-bridge/verification depth built for Godot specifically.

### Quality Assurance Philosophy

The L1–L4 verifier is the single most distinctive architectural idea in the product: static analysis, headless execution, live rendering, and vision-based scoring, applied in sequence, so a generated game is checked against what it actually does when run — not just what the code appears to say.

### Supporting Infrastructure Around the Game Core

- **Narrative/dialogue** (`narrative_generator.py`, `narrative_quest_graph.py`) — quest-graph generation, branching dialogue.
- **Multiplayer scaffolding** (`multiplayer_scaffolder.py`) — WebSocket server patterns, session/room management.
- **Memory** — a four-layer system intended to make the platform improve with use.
- **Cost routing** (`cost_router.py`) — picks between LLM providers (Puter, Google, Groq, OpenRouter, OpenAI) by availability/price.
- **Licensing** — RSA/JWT-based activation, machine-binding, grace periods, built for a $49–$1,999/month Stripe-tiered commercial product.

---

## Part 2 — Known Defects (Current State)

| # | Component | File(s) | Defect |
|---|---|---|---|
| 1 | Godot live bridge | `routes/godot.py` | `/godot/live` WebSocket handler never reads `command_result` messages from the plugin. `_handle_command_result_from_plugin()` exists but is never called. Every live command times out. |
| 2 | Roblox publish | `routes/roblox.py` | `_run_roblox_pipeline()` searches for a `.rbxl` file but `rojo build` is never invoked anywhere in the codebase. Auto-publish silently no-ops. |
| 3 | Memory persistence | `memory/semantic.py`, `memory/graph.py` | Both are in-process objects with no `flush()` method, though `routes/learn.py` calls `.flush()` on both after every run. Silently swallowed by a bare `except`. Learned content does not survive restart. |
| 4 | Custom Godot test plans | `routes/godot.py` (~line 347) | `steps=[]  # simplified; full deserialization omitted for brevity` — custom test plans are discarded and replaced with an empty plan. |
| 5 | MMO backend generation | `core/mmo_backend_generator.py` | `_llm()` returns raw, unparsed LLM text and writes it directly to disk as source files with zero sanitization. When the model wraps output in JSON or markdown fences (which it does, per the Celaris v1 build), the resulting `.js`/`.py` files fail to parse entirely. No syntax gate exists anywhere in this path. |
| 6 | Version coherence | `main.py` | Four different version strings reported across one file (`5.5.0`, `5.3.0`, `3.2.0`, `3.12`). |

**Root pattern across defects 1, 2, and 5:** individually correct components whose connecting seam was never exercised end-to-end. This is the dominant failure mode in the codebase and should be treated as a standing engineering principle going forward, not just three isolated bugs.

---

## Part 3 — New Addition: Asset Acquisition Router

A specialized router that, based on the detected game genre/platform, dispatches the existing Node.js `agent/` service (Puppeteer-based, already used for `/learn` and `/search`) to browse free game-asset sites and download matching **sprite/model, sound effect, and music assets** needed for the build — rather than requiring the developer to source these manually.

**Why the Node.js agent specifically:** it already has Puppeteer + stealth plugins installed and working for web scraping (confirmed in `agent/package.json`), so this reuses existing, tested infrastructure rather than adding a new scraping stack.

**Suggested source pool** (license-filtered, CC0/royalty-free only):
- Assets/sprites/models: OpenGameArt, Kenney.nl, itch.io (free asset packs)
- SFX: Freesound.org, Kenney Audio packs
- Music: incompetech (Kevin MacLeod, CC-BY), Freesound, OpenGameArt audio section

**Trigger point in the pipeline:** after genre/platform detection (`game_architect.py`) and before or alongside the parallel generation phase, so assets are ready by the time the stitched ZIP is assembled.

---

# Fix Roadmap — 3 Independent Phases

Each phase is scoped to be executable on its own, by a different person or session, without waiting on the others. No phase depends on another phase's code changes to be functional.

---

## Phase A — Engine Bridge Repairs
**Goal:** Make the Godot and Roblox integrations actually do what they claim to do.
**Independent because:** touches only `routes/godot.py` and `routes/roblox.py` — no shared state with Phase B or C.

### A1. Fix Godot command_result handling
- File: `routes/godot.py`
- Add `elif msg_type == "command_result": await _handle_command_result_from_plugin(msg)` to the `/godot/live` WebSocket handler's branch chain.
- **Verify:** run Godot with the `ProsperDock.gd` plugin loaded, connect via `/godot/live`, send a real command through `POST /godot/command`, confirm the HTTP response returns the plugin's actual result instead of timing out.

### A2. Implement custom Godot test plan deserialization
- File: `routes/godot.py` (~line 347)
- Replace the `steps=[]` stub with real parsing of the incoming test plan JSON into step objects.
- **Verify:** submit a custom test plan with 2+ distinct steps, confirm both execute against the running instance.

### A3. Wire `rojo build` into the Roblox publish pipeline
- File: `routes/roblox.py`, `_run_roblox_pipeline()`
- Add a `subprocess` call to `rojo build` (check `shutil.which("rojo")` first; raise a clear error if missing rather than silently continuing).
- **Verify:** run a build with `auto_publish=true`, confirm a real `.rbxl` file is produced on disk and `publish_place()` is actually invoked.

### A4. Deep, time-boxed `/learn` and `/search` with LLM-directed query planning
Current state: `routes/learn.py` does a BFS crawl seeded from a starting URL/topic, dispatched to the Node.js agent, with dedup state tracking. `routes/search.py` does a single-shot search-and-return. Neither goes deep by default, neither runs for a caller-specified duration, and neither uses an LLM to decide *what* to search beyond the initial query.

**A4.1 — LLM-directed search planning (replaces raw-URL-driven crawling as the default mode)**
- New module: `core/search_planner.py`
- Given a topic/query, an LLM call generates an initial set of search queries (not URLs) covering the topic from multiple angles — e.g. for "Roblox DataStore best practices": official docs, common failure modes, community-reported edge cases, performance benchmarks, migration guides.
- After each batch of results is fetched and summarized, the LLM is called again with what's been learned so far and decides on **sub-searches**: gaps, follow-up questions, contradictions to resolve, deeper dives on promising threads. This repeats until either the time budget expires or the LLM assesses coverage is sufficient.
- **Direct URLs remain supported but become the exception path, not the default** — if a caller supplies a specific URL, use it directly (skip query planning for that seed). Otherwise, the LLM always decides what to search; no raw URL requirement for normal use.

**A4.2 — Time-boxed depth**
- `POST /learn` and `POST /search` accept a `duration_seconds` (or `max_minutes`) parameter.
- The agent loop (plan → search → fetch → summarize → sub-search) runs continuously until the time budget is consumed, not until some small fixed page-count is hit. On "normal" settings this should still mean real depth — the time box is the actual limiter, not conservative default page/query caps.
- Progress is streamed or pollable (`GET /learn/{job_id}/status`) so the UI can show live progress during a long run.

**A4.3 — Guaranteed indexing, verifiably**
- At the end of a `/learn` run, every crystallized finding must be written through the now-fixed `flush()` methods (Phase B item B3) into semantic + graph memory, and the run isn't marked `DONE` until a **read-back check** confirms it: query the memory layer for the topic just learned and confirm non-empty, relevant results come back before flipping status to done.
- If the read-back check fails, the job status is `FLUSH_VERIFICATION_FAILED`, not `DONE` — this must be a visible, non-silent failure state, unlike the current bare `except` swallow.

**Verify:** run `/learn` with a 10-minute budget on a real topic, confirm the LLM planner generates and executes multiple rounds of sub-searches (visible in logs/status), confirm the read-back check passes, confirm the same topic queried via `/search` immediately after surfaces the newly learned content.

**Phase A exit criteria:** both engine bridges function end-to-end against a real running engine, not mocked. `/learn` and `/search` run LLM-directed, time-boxed, and verifiably index into memory.

---

## Phase B — Generation Pipeline Hardening
**Goal:** Guarantee every generated file that reaches a user is syntactically valid, and that learned/researched content actually persists.
**Independent because:** touches only `core/mmo_backend_generator.py` and `memory/semantic.py` / `memory/graph.py` — no overlap with Phase A's route files.

### B1. Add output sanitization to the MMO backend generator
- File: `core/mmo_backend_generator.py`
- Add a `_clean_code()` function that strips markdown fences and unwraps single-key JSON-object responses before any `sf.add(path, content)` call.
- Apply to all three `_llm()` call sites: `_gen_service_main`, `_gen_service_models`, `_gen_websocket_handler`.

### B2. Add a mechanical syntax gate before any file is shipped
- Apply codebase-wide, starting with `mmo_backend_generator.py` and `game_architect.py`.
- After writing each generated file, run it through `ast.parse()` (Python) or `node --check` (JS/TS) as a subprocess.
- On failure: retry once with an explicit correction prompt ("your last output was not valid code — return ONLY the raw file contents, no wrapper"), or flag the file as `FAILED_SYNTAX_CHECK` in the build manifest so it's visible rather than silently shipped broken.

### B3. Implement real persistence for semantic/graph memory
- Files: `memory/semantic.py`, `memory/graph.py`
- Add `async def flush(self)` methods that write to disk (SQLite or JSON, whichever is faster to implement correctly) and survive process restart.
- **Verify:** run `/learn` end-to-end, confirm no AttributeError in logs, restart the process, confirm previously-learned data is still retrievable.

### B4. Memory crystals must be visible in the UI and actually consulted during codegen
Current state: even once B3 fixes persistence, there's no confirmed path where (a) a user can see what's been learned, or (b) generation code actually queries memory before writing something related to it. Persistence alone doesn't guarantee use.

**B4.1 — UI visibility**
- New/extended frontend page (likely `LearnPage.tsx` or a new `MemoryPage.tsx`) that lists crystallized memory entries: topic, source, timestamp, and a preview of the crystallized content, pulled live from the semantic/graph memory read endpoints.
- Each crystal should be inspectable (click through to full content) and show which memory layer(s) it lives in.
- This is a verification surface as much as a feature — if a `/learn` run completed but nothing shows up here, that's a visible signal something's still broken, rather than a silent failure the way the current `flush()` bug is.

**B4.2 — Mandatory memory consultation during related codegen**
- Any generation call in `game_architect.py`, `mmo_backend_generator.py`, `godot_generator.py`, etc. that touches a topic/platform/genre with existing memory crystals must query semantic + graph memory for relevant prior learning **before** constructing its LLM prompt, and inject relevant crystals into the prompt context.
- Concretely: before generating Roblox DataStore code, query memory for "Roblox DataStore" crystals; if found, include their key findings in the system/user prompt rather than generating from the base model's training data alone.
- This should be logged and visible — the build manifest/job status should record which crystals were consulted for which generated file, so it's provable (not just claimed) that a `/learn` run on a topic actually changed subsequent generation behavior.
- **Verify:** run `/learn` on a specific, checkable fact (e.g. a real Roblox API detail), then trigger generation of code that should use it, and confirm both (a) the crystal appears correctly in the UI per B4.1, and (b) the generated code's output or manifest shows that crystal was pulled into context — not just that it theoretically could have been.

**Phase B exit criteria:** a generated backend build for a spec like Celaris produces files that pass `node --check` / `ast.parse()` before reaching the ZIP; `/learn` output survives a restart, is visible in the UI, and is demonstrably consulted by generation calls on related topics.

---

## Phase C — Asset Acquisition Router (New Feature)
**Goal:** Automatically source free, correctly-licensed sprite/sound/music assets matched to the detected game genre, using the existing Node.js agent.
**Independent because:** entirely new code path — a new route + a new core module + reuse of the existing `agent/` service's scraping capability. Does not modify Phase A or B files.

### C1. New core module: `core/asset_router.py`
- Input: `GDDBuildSpec` (already produced by `gdd_parser.py` — no changes needed upstream)
- Maps genre/platform → asset search terms (e.g. "sci-fi MMO" → "space ship sprites," "sci-fi ambient music," "laser sfx")
- Maintains a curated source allowlist (CC0/royalty-free only):
  - Visual: OpenGameArt.org, Kenney.nl, itch.io free packs
  - SFX: Freesound.org, Kenney Audio
  - Music: incompetech.com, OpenGameArt audio

### C2. New route: `routes/asset_fetch.py`
- `POST /assets/fetch` — accepts a `GDDBuildSpec`-derived query, dispatches to the Node.js agent service via its existing HTTP interface (same pattern as `routes/learn.py`'s `AGENT_URL` dependency)
- Node agent (already Puppeteer-equipped) browses the allowlisted sites, identifies matching downloadable assets, respects each site's robots.txt and license terms, downloads to a job-scoped temp directory
- Returns a manifest: `{asset_type, filename, source_url, license}` per downloaded file

### C3. Wire into the build pipeline
- File: `game_conductor_mmo.py` or `game_architect.py` (insertion point only — no changes to existing generation logic)
- Add asset-fetch as a 6th parallel task alongside backend/UI/Godot/balance/economy generation
- File: `game_stitcher_mmo.py`
- Include fetched assets in the final ZIP under an `/assets` directory, with a `LICENSES.md` listing source + license per file (important for user compliance — CC-BY assets like incompetech tracks require attribution)

### C4. Safety/compliance guardrails
- License allowlist enforced in code, not just by source selection — reject any asset whose listed license isn't CC0, CC-BY, or explicit "free for commercial use"
- Rate-limit requests to each source site to avoid hammering free asset hosts
- Cache fetched assets by genre tag so repeated builds of similar games don't re-scrape unnecessarily

**Phase C exit criteria:** a build request for a given genre returns a ZIP containing genre-appropriate placeholder sprites, SFX, and music, each with a recorded source and license, with zero manual asset sourcing required from the developer.

---

## Summary

| Phase | Scope | Files Touched | Depends On |
|---|---|---|---|
| A | Engine bridge repairs (Godot + Roblox) + LLM-directed, time-boxed, verifiably-indexed `/learn` & `/search` | `routes/godot.py`, `routes/roblox.py`, `routes/learn.py`, `routes/search.py`, `core/search_planner.py` (new) | Nothing |
| B | Generation hardening + memory persistence + memory UI visibility + mandatory memory use in codegen | `core/mmo_backend_generator.py`, `memory/semantic.py`, `memory/graph.py`, frontend memory page, `game_architect.py` / `mmo_backend_generator.py` / `godot_generator.py` prompt construction | Nothing |
| C | Asset acquisition router (new feature) | `core/asset_router.py` (new), `routes/asset_fetch.py` (new), insertion points in `game_conductor_mmo.py` / `game_stitcher_mmo.py` | Nothing (uses existing `agent/` service as-is) |

All three phases can be assigned and executed in parallel by separate sessions or people with no merge conflicts, since they touch entirely disjoint sets of files.

**One honest caveat:** A4's read-back verification and B4's UI-visibility/mandatory-consultation work both assume `flush()` actually persists data — which is B3's fix. If A and B run truly in parallel with no coordination, A4 should build against a temporary in-memory-only assumption and re-run its verification step once B3 lands, rather than blocking on it. Not a hard dependency, but worth a five-minute sync between whoever owns A and B so A4's "verify read-back" step isn't debugged against a still-broken flush().
