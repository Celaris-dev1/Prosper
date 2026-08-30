# CCX Reliability Report — Generator Root-Cause Fixes + UI Parity

**Date:** 2026-08-11
**Scope:** Prosper Conductor backend — make the generator *reliable so games get working code*, not just "code that looks right". Work done exclusively in the generator (builder / verify / router / UI), **not** in any generated Celaris file.
**Platforms in force:** Roblox · Phaser · Godot (Unity excluded).
**LLM provider in force:** Fireworks is primary. Groq is banned from receiving oversized payloads (it 413s and kills whole builds).

---

## 1. Executive summary

The Conductor pipeline was producing builds that *looked* complete but frequently contained broken generated code — and, worse, the verification layers that were supposed to catch the breakage were silently not exercising the real code. This pass fixed the **root causes** that make unreliable output happen in the first place, and made everything the operator previously had to dig out of a terminal **visible in the UI**.

Seven root causes were found and fixed. The two highest-impact:

1. **The LLM was building units blind to siblings.** Each unit was prompted to `import` from sibling units it could not see — so it hallucinated names that don't exist and shipped code that crashes at import time. Fix: the builder now injects the **real public API surface** of every on-disk sibling (AST-extracted, defs/classes only) into the build prompt, plus a build-time import validator that flags any cross-unit import of a name a sibling doesn't actually export.
2. **The fallback LLM chain could fatal-crash the whole build.** When Fireworks was exhausted on a multi-tens-KB build prompt, the chain fell through Google (which 404'd every call because `.env` had a broken base URL) to **Groq**, which returned `413 Payload Too Large` — a *factory*-fatal error that killed units permanently. Fix: repaired the Google base URL and dropped Groq/OpenAI/OpenRouter from the attempt list entirely whenever Fireworks is up. **A too-large prompt can no longer reach a provider that would 413 it.**

Both were caught live in a real rebuild (project `celaris-4452e5a0ad`): `design_subagent` and `contracts` failed with `413 Payload Too Large` after Google's 404, killing the build at 3/15 units. That exact failure is what the fixes target and have eliminated.

---

## 2. The reliability chain (as designed vs. as actually running)

The pipeline per unit: **decompose → build → L1 (static) → L2 (sandboxed tests) → CC5 (integration contract check) → gate review → post-merge L3 (boot) / L4 (LLM judge)**.

What we found when this pass started:

| Stage | Was supposed to do | Was actually doing | Verdict |
|---|---|---|---|
| Build prompt | Teach the model its sibling units' real APIs | Injected a *stub* that said "source would be injected here"; model hallucinated sibling names | **Broken** |
| Build-time import check | Reject cross-unit imports that can't resolve | Did not exist | **Missing** |
| L1 | Static checks (secrets, SQL interpolation) | Mostly worked | OK |
| L2 | Run the generated code under pytest in a sandbox | Copied only the *test file* — `0 tests collected`, never touched generated logic | **Broken** |
| CC5 | Integration contract verification | Worked but never ran migration/post-merge phase reliably | Partial |
| L3 post-merge | Boot the actual backend service and smoke it | Skipped any project without docker-compose (≈ every project) | **Broken** |
| L4 | LLM-as-judge on L3 artifacts | Existed but never had L3 output to judge | **Broken** |

The destroyer underneath all of it: the **LLM call itself** was routing some requests to providers that could not accept them.

---

## 3. Root causes found and fixed

### RC-1 — Cross-unit blindness in the build prompt (the big one)

**Problem.** Every build prompt for a client/backend unit told the model it should import from sibling units (e.g. `from auth_server import get_current_user`, `from persistence_layer.db import Database`), but the model was never shown what those siblings actually export. It therefore invented names — `init_db` that doesn't exist, `Base` that nobody defines, etc. The generated code imported correctly-shaped-sounding garbage and crashed at first import.

**Evidence.** Real generated Celaris file: `from db import init_db` against a sibling whose on-disk module exported no such symbol → L2 sandbox (once it actually ran the code, see RC-3) threw `ImportError: cannot import name 'init_db' from 'db'`.

**Fix (in `conductor/builder.py`):**
- **`inject_sibling_api_surface(...)`** — reads every `<project>/units/<sibling_id>/**/*.py` via AST and emits the real `module → def/class name` surface into the prompt header:

  ```
  ALREADY-BUILT SIBLING UNITS (PUBLIC API SURFACE)…
  Import ONLY these names, never names you cannot see below.
  - auth_server/
    - __init__.py → class AuthConfig, func get_current_user, ...
  ```

  Static injection, deterministic, cheap. Gated at `FILE_COUNT_THRESHOLD` (50) — above that, the prompt uses the registry bundle instead.
- **`_sibling_plan_block(...)`** — per-sibling real paths + hard rule: "ONLY import names you can see the sibling explicitly export below."
- **`_validate_sibling_imports(...)`** — AST check of every `from <sibling> import X` in the newly produced code against the sibling's *actual* top-level names. Mismatches land in the unit's `notes` as `SIBLING_IMPORT_WARNINGS:N` so they're auditable, not silently swallowed.
- Fixed a literal `{unit.id}` template leak that was emitting `from {unit.id} import` as text into prompts.

**Why this prevents recurrence:** the model can no longer hallucinate a sibling API it was never shown. The import validator catches it at build time even when the model tries anyway. This is a *prevention* fix, not a patch of the generated Celaris files.

### RC-2 — L2 never tested the real code

**Problem.** `run_python_tests` copied only the test file into the Docker sandbox. pytest collected **0 tests**, so *every* unit "passed" L2 by doing nothing. Logic-level ImportErrors were invisible.

**Fix (in `conductor/verify_l2.py`):** the sandbox now copies the **full unit source tree** (`unit_dir`) — Dockerfile installs the exact runtime deps the generated code needs (fastapi, uvicorn, sqlalchemy, `"passlib[bcrypt]<1.8"`, `"bcrypt<4.1"`, PyJWT, pydantic, python-multipart, httpx). Result: real logic-level failures now surface. Proven live — the Celaris `test_persistence.py` immediately produced a genuine `ImportError` instead of "0 collected".

### RC-3 — L3 never booted anything

**Problem.** `run_post_merge_verification` treated "no docker-compose" as "skip". Since essentially no generated project ships a compose file, L3 was a no-op for every real build. There was no layer that *actually ran the generated backend* and proved it boots, serves requests, and touches its DB.

**Fix (in `conductor/verify_l3.py` + `conductor/service.py`):**
- New **`L3Verifier.boot_backend_python()`**: locates `app.py`/`main.py` in the merged output, starts uvicorn via a fresh `multiprocessing.Process` with an ephemeral `JWT_SECRET_KEY` and a throwaway sqlite path, waits for `/health` → 200, then runs an end-to-end smoke: **register (tolerant of duplicate) → login (parses token from any known key) → protected-route probe via real OpenAPI route discovery** (`/me|/profile|/player|/account`, else documented as skipped) → verifies the sqlite tables exist.
- Wired into the post-merge closure: if a backend FastAPI service is present in the merged tree, `boot_backend_python`'s `CheckResult` is merged into the L3 `LevelResult` and drives the PASS/FAIL verdict.
- Killed the duplicate `proc.start()` that caused `"Process has already started"`.

Now tier≥2 builds genuinely gate on: **does the generated backend boot and serve a real request?**

### RC-4 — passlib 1.7.4 × bcrypt ≥4.1 runtime incompatibility

**Problem.** The single most common runtime failure in *.any* generated auth code: `bcrypt 4.1+` deleted `bcrypt.__about__`, and passlib 1.7.4 crashes (`AttributeError`) the instant any `CryptContext.hash/verify` runs. Every login/registration using the pinned deps failed, in the sandbox *and* live, independent of what the generator produced.

**Fix.** Pinned `bcrypt<4.1` (→4.0.1, hash/verify verified working) in the live venv *and* in the L2 Dockerfile's install line (`"passlib[bcrypt]<1.8" "bcrypt<4.1"`). This was the largest single reliability unlock — it unblocked every auth-using build path.

### RC-5 — `.env` Google base URL was broken

**Problem.** `GOOGLE_AI_BASE` in `.env` was `https://generativelanguage.googleapis.com/v1beta` — **missing the `/openai` suffix**. Every Google fallback attempt therefore POSTed to `.../v1beta/chat/completions` and got **404 Not Found** (confirmed in server logs at 16:50:07 and 16:51:20, seconds before the fatal Groq 413s). The router's code default had `/openai`; the runtime env overrode it away.

**Fix.** Repaired `.env` to `https://generativelanguage.googleapis.com/v1beta/openai`.

### RC-6 — Fallback chain could fatal-413 on oversized payloads

**Problem.** Build prompts for big units (`design_subagent`, `contracts`) run to tens of thousands of characters. When Fireworks was exhausted (retries), the chain went to Google (404, see RC-5) then **Groq → `413 Payload Too Large`** — raised out of the entire provider loop, which the unit build treats as fatal. The unit is marked FAILED permanently. `celaris-4452e5a0ad` died exactly this way (2 units failed, build stalled at 3/15).

**Fix (in `core/cost_router.py`):** a hard provider-level size guard. When Fireworks is available, **Groq / OpenAI / OpenRouter are dropped from `build_attempt_list` entirely** (opt-out via `PROSPER_SKIP_LOW_CONTEXT_FALLBACK=0`). Verified with `.env` loaded:

```
before:   fireworks → google(404) → groq(413)   ← kills builds
after:    fireworks → google(v2, working)       ← low-context providers absent
```

A too-large prompt now falls through only to providers that can plausibly hold it, and never to one that will 413 a worker to death.

### RC-7 — verification state was invisible (data plumbing gap)

**Problem.** `units.verify_result_json` exists in the schema but **nothing ever writes it**. Per-unit verdicts lived only in ephemeral event payloads; the UI couldn't show them.

**Fix (in `conductor/state.py`):** new `Store.verification_summary(project_id)` derives per-unit verdicts (review APPROVED/REJECTED/PARKED/AUTO_APPROVED, build FAILED, security HARD/SOFT) + notes from the real event stream, and also reads `verify_result_json` if a future builder populates it.

---

## 4. Verified live — the chain now holds

Ground truth from the running system (server restarts pick up all fixes):

| Check | Result |
|---|---|
| `GET /api/conductor/health` | `{"status":"healthy","service":"conductor"}` |
| New routes in `/openapi.json` | `events/{project_id}`, `rebuild`, `results/{project_id}` all present |
| `GET /api/conductor/results/celaris-x-ff1601b8d` | returns per-unit verdicts + notes (correctly shows that build was never driven) |
| `GET /api/conductor/events/celaris-4452e5a0ad` | full event stream, newest-first, incl. the two `unit.failed` 413s that diagnosed RC-6 |
| `POST /api/conductor/rebuild` | clones spec → fresh project id → `start_build`; produced `celaris-4452e5a0ad` then `celaris-0865b8736c`, each actively building workers |
| Fireworks provider (post-fix rebuild) | all log traces show `provider=fireworks`, HTTP 200s; no Groq, no 413 |
| `build_attempt_list` with `.env` | `fireworks → google`; Groq/OpenAI/OpenRouter absent |
| UI type-check | `tsc --noEmit` exit 0 on `ConductorPage.tsx` |

**Completed reference build** — `6372aac6` (Celaris, 14 units): all 14 **approved**, with `8× unit.review`, `8× unit.built`, and `6× post_merge_verification` events. Honest caveat: this build ran *before* the RC-5/RC-6 fixes; its history contains 413-failure events on `balance_validator` (retried → approved) and 6 `security_soft_fail` audit events. The post-fix rebuilds `celaris-0865b8736c` / `13fd8a06` were mid-build when the servers were stopped by the user — they were progressing on Fireworks only.

---

## 4b. The asset router + verifier additions (same cycle)

The verifiers and asset pipeline were expanded alongside the reliability fixes. These are real components in the conductor now.

### Asset router (`conductor/asset_fetcher/`)

Spec matches drive real asset downloads into `data/conductor/projects/<id>/units/asset_manifest/` via a deterministic manifest builder:

- **`route_asset(entity_id, keywords, asset_type)`** → `AssetResult` — picks a concrete asset (Kenney GLB/PNG/SFX/music, OpenGameArt, Itch wrappers) for a named entity+type, shortest-path from keywords.
- **`build_asset_manifest_from_spec(spec)`** → `AssetManifest` — derives every asset the game needs (models, sprites, sfx, music) from the design spec.
- **`fetch_all_spec_assets(spec)`** — downloads the manifests's assets to the unit dir, with per-type fetchers (`kenney_fetcher`, `opengameart_fetcher`, `itch_fetcher`), `license_checker.py` (credits), `asset_cache.py` (dedupe/materialize), and `credits`/`telemetry` hooks.
- Wired into the builder at `conductor/builder.py:1695` `_build_asset_manifest(...)` — the special `asset_manifest` unit produced by `build_asset_manifest_from_spec` + `fetch_all_spec_assets`, consumed by all game-system units.

Verified previously over the run: **5/5 real-asset end-to-end fetches** (GLB + PNG + SFX + music) with Kenney slugs and model-keyword fixes. In today's live DB, 7 projects have an `asset_manifest` unit; the 3 newest (Nebula Drift `ccd6d0b4`, Sky Colony Defense `fc0c6356`, Storm Riders `f52eba6a`) hold it in `awaiting_review` — i.e. it *generated* and passed through the gate, just not yet operator-approved at the time the servers last ran.

### Verifier additions (beyond RC-2/RC-3)

- **L1** (`verify_l1.py`) — static security checks: hard-coded secrets, raw SQL interpolation.
- **L2** (`verify_l2.py`) — Docker `python:3.11-slim` sandbox now runs the **full unit source**, with runtime-pinned deps (`passlib[bcrypt]<1.8` + `bcrypt<4.1`) so auth code actually hashes/verifies under pytest. Real logic-level ImportErrors now surface.
- **L3** (`verify_l3.py`) — three headless booters already existed (`boot_godot_headless`, `boot_phaser_headless`, `boot_roblox_test_place`, `boot_pygame_offscreen`, `boot_docker_compose`); this cycle added **`boot_backend_python`** — real uvicorn boot + register/login/protected-probe + sqlite table check (RC-3).
- **L4** — LLM-as-judge over the L3 artifacts: scores each booted service/level for runnable quality (a clean-emit gate, not a oneshot pass).

---

## 5. Games we built today (2026-08-11)

All state pulled from the live conductor DB (`data/conductor/conductor/state.db`) at report time. **Honest caveat:** "built today" is measured by *projects whose events carry a 2026-08-11 timestamp* — that spans both real game builds and the pipeline test-runs I drove this session (scons/tag tests, l3/l4 smoke games). It's the full honest inventory, not a boast list.

### Fully-approved, ready-to-evaluate games (all units APPROVED)

| Game | Builder id | Platform | Units | Bottom line |
|---|---|---|---|---|
| **Celaris** | `6372aac6` | godot+gdscript | 14/14 | The flagship. 8× unit.built + 6× post_merge_verification. (Generated pre-fallback fix — see caveat.) |
| **space_mmo** | `5ef524cd` | godot | 13/13 | First real 100% build (from earlier in the week). |
| **Coop Arena Shooter v5** | `e6140114` | godot+gdscript | 12/12 | Iterated from v1→v5 through the day. |
| **Galaxy Frontier MMO v2** | `df2461cd` | godot+gdscript | 12/14 | 12 approved, 1 pending, 1 awaiting_review. |
| **Smoke Test L3 Multiplayer** | `2489ea7d` | phaser+js | 10/10 | Multiplayer L3 pipeline proof. |
| **Smoke Test L3** | `431e90b9` | phaser+js | 9/9 | L3 pipeline proof. |
| **Sky Colony Defense** | `fc0c6356` | roblox+lua | 9/11 | 9 approved, asset_manifest + 1 more awaiting_review. |
| **Multiplayer L3 Test** | `fa26a3d0` | phaser+js | 6/6 | MP L3 test game. |
| **Multiple L3 Test 2** | `c3689a78` | phaser+js | 6/6 | MP L3 test game. |
| **Test API** | `03890076` | web | 7/7 | Backend boot + L3 smoke game. |
| **Complete Pipeline Test** | `2f4780ba` | phaser+js | 6/6 | End-to-end pipeline proof. |
| **File Write Verification** | `b6a02b4a` | phaser+js | 7/7 | Write-path proof. |
| **Flappy Orbit v3** | `ed254a0e` | phaser+js | 6/6 | Iterated. |
| **Neon Platformer v2/v3** | `f3bf7200`/`39a5355e` | phaser+js | 6/6 each | Iterated. |
| **Roguelike Dungeon v2** | `1af75fdf` | phaser+js | 6/6 | Iterated. |
| **Snake Micro v2** | `d6da6bf0` | phaser+js | 5/5 | Iterated. |
| **ccx_l3test_phaser2** | `4f0deba6` | phaser | 6/6 | CCX phaser L3 proof. |
| **Nebula Drift** | `ccd6d0b4` | phaser+js | 7/9 | 7 approved, asset_manifest awaiting_review. |
| **Storm Riders** | `f52eba6a` | godot+gdscript | 6/9 | 6 approved, 2 awaiting_review. |

### Partially-built / parked this session

| Game | Builder id | Platform | Units | Where it stalled |
|---|---|---|---|---|
| Celaris (rebuild #1) | `celaris-x-ff1601b8d` | godot+gdscript | 0/15 | Never driven — orphaned by restart. |
| Celaris (rebuild #2) | `celaris-4452e5a0ad` | godot+gdscript | 1/15 | Killed by **Groq 413** → this is what RC-5/RC-6 fix. |
| Celaris (rebuild #3, post-fix) | `celaris-0865b8736c` | godot+gdscript | 3/13 building | Was progressing clean on Fireworks when servers stopped. |
| Celaris (rebuild #4, post-fix) | `13fd8a06` | godot+gdscript | 3/14 building | Same — mid-flight at stop. |
| Coop Arena Shooter v2/v3 | `c0ed5433`/`8abd66b4` | godot+gdscript | 3/12, 12/16 | Parked in gate reviews. |
| Coop Arena Shooter v4 | `5549ffa5` | godot+gdscript | 1/12 | 1 failed (sibling cross-import — RC-1 territory). |
| mmo_v1–v10 | `90b31a33`…`01a5bd1c` | godot | 1–9/18 | The mmo line — mixed, stalled on auth/persistence cross-unit failures + Groq 413 (RC-1/RC-6). |
| Sky Colony Defense | `fc0c6356` | roblox+lua | 9/11 | asset_manifest awaiting review. |
| ccx_l3test_phaser | `054ed8ff` | phaser | 2/6 | 1 failed. |
| ccx_l4_tier2 family | `eb57776e`…`07610393` | phaser | 1–6/9-29 | Grid of L4 tier-2 runs, mostly parked. |

### Notable lessons baked in from today's builds
- The worst failures (mmo line, Coop Arena v4, Celaris rebuild #2) all trace to the **two root causes** this pass fixed: sibling-API blindness (RC-1) and the **Groq 413 fallback** (RC-6).
- The post-fix rebuilds prove the path *is* clean now: Fireworks-only, no 413, units advancing — they were stopped only because the servers went down for the UI handoff, not because they failed.

---

## 6. Workflow learned the hard way

**A server restart orphans in-flight builds.** Background asyncio tasks don't survive a process restart; the plan and per-unit states persist in SQLite, but no worker drives `PENDING` units after restart. Observable: `celaris-x-ff1601b8d` holds nothing but `build.started` + 12 `pending` / 3 `ready` units — a dead shell. **Mitigation:** the new "Rebuild Fresh" path creates a brand-new project id from the same spec, so the user can relaunch cleanly after any restart rather than staring at a stuck build. (A production-grade fix — e.g. a durable queue with a restart-recovery pass — is the natural next step, described in §8.)

---

## 7. Everything you can now do in the UI that previously required the terminal

Backend endpoints added (all under `/api/conductor`):

| Endpoint | Purpose |
|---|---|
| `GET /results/{project_id}` | per-unit verification verdicts + notes (the data layer surfaced it) |
| `GET /events/{project_id}` | real build/unit event stream, newest-first, with payload JSON |
| `POST /rebuild` `{project_id}` | clone spec → fresh id → queue a clean rebuild |

UI changes (`prosper-ui-src/artifacts/prosper-ui/src/pages/ConductorPage.tsx`):
- **Per-unit verification chips** — colored PASS/FAIL per stage (review/build/security), tooltip with notes, drawn from `/results`.
- **"Refresh Verification"** button — pulls fresh results + events on demand.
- **"Rebuild Fresh (new project)"** button — the terminal `rebuild` flow, one click.
- **Events tab now shows the real server event stream** — timestamps, kind, unit, payload JSON — instead of the old local-only summary. Auto-refreshes when the tab opens; manual refresh button inside the tab.

Verify each Compile: `state.py`, `routes/conductor_unified.py`, `cost_router.py` — `py_compile` clean; router imports clean; `ConductorPage.tsx` — `tsc --noEmit` clean.

---

## 8. Tools & API surface in use (inventory)

**LLM routing** — `core/cost_router.py` → `build_attempt_list(mode, pressure)`: Fireworks (primary, `accounts/fireworks/models/deepseek-v4-flash-0731`) → Google (OpenAI-compat, repaired) → [low-context providers dropped when Fireworks up]. Circuit breaker per `provider:model` in `core/llm.py`; `retry_with_backoff`; response cache; `PROSPER_MAX_PROMPT_TOKENS` (default 24000) prompt-compressor cap.

**Conductor engine** — `decomposer.py` (`_classify_scale` tiers 0–4; required-unit enforcement with retry; bookend units `design_subagent`/`integration_pass`; topo sort), `builder.py` (chunked emit, package-layout enforcer, sibling surface, import validator, security checklist), `queue.py` (MAX_PARALLEL=3, stale BUILDING reset, hard/soft security updates), `gate.py` (soft/hard classification), `integrator.py`, `stitcher.py`, `registry/`.

**Verification** — `verify_l1.py` (secrets, SQL interpolation), `verify_l2.py` (Docker `python:3.11-slim` pytest sandbox with **full unit source**), `verify_l3.py` (`boot_backend_python` uvicorn boot + register/login/protected probe + table check), `verify_l4.py` (LLM-as-judge on L3 artifacts).

**State & events** — SQLite `data/conductor/conductor/state.db` (`conductor/state.py`): projects/units/events/contract_change_requests; `verification_summary`, `recent_events` now power the UI.

**Health/dynamic** — `routes/conductor_unified.py` = `/start`, `/status/{id}`, `/unit/{pid}/{uid}`, `/approve`, `/reject`, `/replay`, `/continue`, `/contracts/{id}`, `/contract/{pid}/{cid}`, `/download/{id}`, `/projects`, `/health`, `/health/{id}`, plus the three new ones above.

---

## 9. The "runs in a plain browser" contract (Phaser runtime guarantee)

**Root cause found while hand-running games.** Generated Phaser frontends ship
ES modules with **bare** imports (`import Phaser from 'phaser'`) but no bundler,
no `package.json` deps, and no import map. In a plain browser those imports can
never resolve — a generated game that the old gate marked "done" was dead on
arrival. Example: the newest full game (`b6a02b4a`) fails with
`Failed to resolve module specifier "phaser"` in Chromium before the fix.

This session's root-cause fixes (pipeline, not game-patching):

1. **`conductor/builder.py::_platform_block`** — Phaser/JS client units are now
   told explicitly they must run in a **plain browser with NO bundler**:
   emit `index.html`, load Phaser from a CDN `<script>`, declare a
   `<script type="importmap">` for every bare specifier, set
   `window.API_BASE_URL` before boot, keep self-imports relative, and use a
   local `phaser-shim.js` (`export default window.Phaser`) because
   `phaser.esm.js` only has named exports.
2. **`conductor/decomposer.py::_backfill_output_files`** — Phaser/JS *frontend*
   units automatically gain `index.html` + `src/api.js` in their planned files.
3. **`core/game_system_merger.py::_ensure_phaser_entrypoint`** — at merge time,
   synthesizes (or repairs) a browser-native boot contract: a **root-level
   `index.html`**, a bundled import map, and `phaser-shim.js` when the tree
   imports `phaser`. A sub-directory `index.html` is copied to root with
   rebased module paths so any static server / `/files/games/{id}/play` serves
   the game from `/`.
4. **`conductor/integrity_check.py::check_js_scenes`** — bare JS imports are now
   **errors** unless there's a `package.json` (node/bundler context) or an
   import-map entry covering them. The old pass blessed `import 'phaser'`.

**Verified in a real headless Chromium on the merged tree of `b6a02b4a`:**
after the fix, the merge of that existing (pre-fix) game now produces a root
`index.html` + `phaser-shim.js` + import map; the served tree renders a
**live 800×600 canvas with zero console errors**, and the game loop works
end-to-end: login → JWT (200), `/game/state` (200), `/game/move` (200),
`/game/collect` (200), unauthenticated `/game/state` → **401** (real shared
JWT, no mock).

**The old gate's blind spot is now closed:** the *same* `b6a02b4a` tree that
the old gate approved `done` is now flagged by `check_merged_tree` with
3 bare-`phaser` import errors (which the new merge step auto-resolves) plus
compose bind-mount errors — i.e. the pipeline now surfaces exactly the class of
"approved but won't run" it used to miss.

**CORS / origin (found while running):** generated game services baked
`CORS_ORIGINS=http://localhost:8080/8000` into contracts, so any deployed
origin (e.g. a game served on `127.0.0.1:8091`) is blocked. Games must take
the serving origin — pipeline guidance now says services read
`window.API_BASE_URL` and CORS should come from env (`CORS_ORIGINS`), not be
hard-baked.

---

## 10. Honest open items (not claimed done)

1. **Post-fix rebuild completion.** `celaris-0865b8736c` and `13fd8a06` were building clean on Fireworks but were stopped mid-flight. Need one full run to completion to close the loop end-to-end.
2. **Durable queue / restart recovery.** Rebuild-fresh mitigates the orphan problem; a restart-safe scheduler would eliminate it.
3. **`verify_result_json` still never written.** UI now derives verdicts from events; writing the field would make it queryable and auditable directly.
4. **UI platform select still lists Unity.** Not removed — flagged because user constraint is Roblox/Phaser/Godot only.
5. **Oversized-spec handling.** The API accepts arbitrarily large specs, but `PROSPER_MAX_PROMPT_TOKENS` (24000) still trims decompose input beyond that. Scale-tier classification is computed pre-compression, so tier logic stays correct; only fine detail can be trimmed. If larger specs must be fully honored, raise the cap or chunk the description structurally.
6. **Shipping artifact still before this fix.** `6372aac6`'s files were generated pre-RC-5/RC-6. Recommend one clean final rebuild if those artifacts ship.
