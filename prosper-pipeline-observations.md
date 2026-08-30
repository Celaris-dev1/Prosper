# Prosper Pipeline Observations
**Date:** August 9, 2026
**Source:** CCX pass 2, CCX pass 3, and manual analysis of 4 real build outputs

This document captures everything observed about the Prosper pipeline — what works, what doesn't, root causes, and patterns. It is the ground truth for planning future CCX passes.

---

## What Works

- Full conductor pipeline runs: spec → plan/decompose → build units → verify → integrate
- Job store accepts build submissions (fixed CCX pass 2)
- Async queue drives units in parallel
- State machine transitions correctly — units park at AWAITING_REVIEW when verification fails
- Gate tri-state: approve / reject / park (fixed CCX pass 2)
- L1 runs per-unit and catches syntax errors
- L2 runs per-unit in sandbox
- Design subagent units generate consistently well
- Contract/OpenAPI units generate consistently well
- Frontend/UI units generate at medium consistency
- Integration pass units generate well
- L3/L4 now wired post-merge (fixed CCX pass 3)
- Tier propagates correctly through UnitBuildResult (fixed CCX pass 3)
- Multiplayer units now correctly get tier 2 (fixed CCX pass 3)

---

## Critical Issues (Blocking Correctness)

### 1. `auto_approve=True` Bypasses ALL Verification
**Severity: Critical**
When `auto_approve=True` is set, it bypasses L1, L2, L3, and L4 entirely. Any build submitted with this flag ships unverified code. This directly contradicts Prosper's core product promise — the L1-L4 verification stack is the differentiator. If this flag is reachable in normal builds, every "verified" badge is a lie.
**Fix needed:** Remove `auto_approve` entirely or gate it behind an explicit human action in the UI with a visible warning. It must never be silently reachable.

### 2. L4 Uses Mocked L1/L2/L3 Results
**Severity: Critical**
The `verify_l4_adapter` passes mocked L1/L2/L3 results to the L4 semantic judge instead of real evidence from previous verification stages. L4 verdicts are therefore meaningless — the judge is evaluating fake data. The entire L4 quorum system produces invalid output.
**Fix needed:** Wire real `VerificationRecord` evidence from L1/L2/L3 into the L4 adapter before the judge is called.

### 3. Backend Service Units Consistently Empty
**Severity: Critical**
Across 4 real builds analyzed, backend service units (auth-service, game-service, player-service, score-service, multiplayer-service) were empty or near-empty in 3 of 4 builds. Root causes:

- **LLM decomposer doesn't reliably include `auth_server`/`world_server`/`persistence_layer`** in its output despite the prompt. These are the backend units — when they're skipped in decomposition, they never get built.
- **LLM decomposer doesn't reliably include `platform_layer`** for multiplayer games, so tier stays at 1 and higher-tier verification never runs.
- **Fallback decomposer (non-LLM path) doesn't inject multiplayer backend systems** — for platformer genre it only produces `core_gameplay` and `ui_system`, no backend.
- **L1 runs security endpoint checks on non-service units** (e.g., `integration_pass`) which have no endpoints. This triggers false failures, burning patch budget on units that don't need those checks.
- **Patch budget exhaustion** — once budget is burned on false failures, legitimate generation attempts have no retries left. Units park empty.

### 4. Verification Cache False Hits on Empty Units
**Severity: Medium**
When `output_files` is empty, the cache key hashes to a fixed value (observed: `e3b0c442...` — the SHA256 of an empty string). Multiple empty units from different builds collide on the same cache key and get treated as cache hits. An empty failed unit's verdict gets reused for subsequent empty units, bypassing any fresh verification attempt.
**Fix needed:** Cache key must include unit ID and job ID, not just output file content hash. Empty `output_files` must never produce a cache hit.

---

## High Severity Issues

### 5. Decomposer Non-Determinism
**Severity: High**
Builds of the same spec type produce different unit sets. Build 3 produced a full UI system (4 TypeScript files). Build 4 produced only `types.ts`. Same pipeline, same genre, different output. The LLM is not reliably following the decomposition prompt. This means Prosper's output quality is non-deterministic and unpredictable from the user's perspective.
**Root cause:** The decomposer prompt is insufficiently constrained. The LLM is making structural decisions it shouldn't be making.
**Fix needed:** Decomposer prompt must include an explicit checklist of required units per genre/platform. LLM output validated against this checklist before proceeding — missing required units trigger a re-decompose, not a build with empty units.

### 6. Generated docker-compose.yml Has YAML Syntax Errors
**Severity: Medium-High**
Infra units generate `docker-compose.yml` files with YAML syntax errors. This means L3's `docker compose up` healthcheck would fail immediately on boot — but currently `boot_phaser_headless` is a stub so the failure is masked. Once L3 is properly implemented, every build with a broken compose file will hard-fail at L3.
**Fix needed:** L1 must validate `docker-compose.yml` with `docker compose config -q`. This check is supposed to exist per the L1 spec but is either not running or not catching these errors.

---

## Medium Severity Issues

### 7. `boot_phaser_headless` Is a Stub — Always Passes
**Severity: Medium**
L3's Phaser boot check (`boot_phaser_headless`) always returns a pass regardless of the actual game output. L3 is technically wired now but the Phaser verification is fake. Any Phaser game — including broken ones — will pass L3.
**Fix needed:** Implement real headless Chromium boot check per the L3 spec: headless Chromium, no console errors, canvas renders ≥1 non-blank frame.

### 8. L1 Runs Security Checks on Wrong Unit Types
**Severity: Medium**
L1 applies API endpoint security checks to units that have no endpoints (e.g., `integration_pass`, design units, contract units). This produces false failures on valid units, burns patch budget unnecessarily, and causes those units to park with exhausted budgets rather than being approved.
**Fix needed:** L1 must check `unit.kind` before applying security endpoint checks. Only `backend_service` and `api` kind units get endpoint security checks.

### 9. `post_merge_verification` Event Not Persisted to Store
**Severity: Low-Medium**
When L3/L4 run post-merge, the verification event is only logged, not persisted to the searchable job store. This means you can't query historical verification results, the audit trail is incomplete, and the Memory system can't learn from past verification outcomes.
**Fix needed:** Persist `post_merge_verification` result to the job store alongside per-unit results.

---

## Build Output Analysis — Pattern Summary

Four builds analyzed. Platform: Phaser. Genre: Multiplayer Platformer.

| Unit Type | Build 1 | Build 2 | Build 3 | Build 4 | Consistency |
|---|---|---|---|---|---|
| Contracts/OpenAPI | ✅ | ❌ | ✅ full | ✅ + schemas | Medium |
| Design subagent | ❌ | ❌ | ✅ 290 lines | ✅ 181 lines | Low-Medium |
| UI system | ❌ | ❌ | ✅ 4 files | ⚠️ 1 file | Low |
| Integration pass | ❌ | ❌ | ✅ | ✅ | Medium |
| Backend services | ✅ partial | ❌ | ❌ | ❌ | Very Low |
| Infra/docker-compose | ✅ | ❌ | ❌ | ❌ | Very Low |
| Tests | ✅ compiled | ✅ compiled | ❌ | ❌ | Low |

**Key observation:** The units that generate consistently well (contracts, design, integration) are documentation/schema/orchestration units. The units that fail consistently (backend services, infra) are implementation units that require the LLM to produce complete, runnable code with all dependencies. The decomposer is also non-deterministic about which units to include at all.

---

## CCX Pass History

### CCX Pass 1 (Nemotron) — Verifier Reconciliation
- 71 tests, 62 passed, 1 skipped, 0 failed
- 6 violations found and fixed
- Signed off CLEAN

### CCX Pass 2 (Mistral Medium)
**Fixed:**
- Job store error on build submission
- JSON array/object parser crash in `_extract_json_and_files`
- Gate tri-state (approve/reject/park)
- Queue honors park → AWAITING_REVIEW
- L2 ADVISORY_FAIL for artifact units
- Tier propagation through UnitBuildResult

**Not completed:** Embedding model fix, in-browser player

### CCX Pass 3 (MiniMax M3)
**Fixed (Task 1 — L3/L4 wiring, 9 fixes):**
- `run_post_merge_verification` wired — now called after `queue.drive()`
- L3 signature mismatch fixed (l3_closure adapter created)
- L4 signature mismatch fixed (l4_closure adapter created)
- Tier always 1 fixed — GameDecomposer now emits `platform_layer`, `tier_for_unit` returns 2 for multiplayer units
- `ProjectSpec` model: added `multiplayer`/`max_players` fields
- `Unit` model: added `multiplayer`/`platform_layer` fields
- `GameSystemUnit.to_unit()`: now copies `platform_layer`/`multiplayer`
- LLM prompt in `_parse`: now passes `multiplayer` to `GameSystemUnit`
- Fallback `GameSystemUnit` constructors: added `multiplayer=True` for multiplayer units

**Not completed:** Asset router reachability (Task 2), Phaser iframe embed (Task 3)

**New issues discovered during pass 3:**
All items in the issues section above.

---

## Priority Order for Next CCX Pass

1. **Remove or gate `auto_approve=True`** — product integrity issue
2. **Wire real verification evidence into L4** — L4 verdicts are currently invalid
3. **Fix cache key collision on empty units** — false cache hits corrupt verification records
4. **Fix L1 unit-type check** — wrong checks on wrong units burn patch budget
5. **Constrain decomposer prompt with required-unit checklist** — root cause of non-determinism
6. **Fix docker-compose YAML validation in L1** — infra units always broken
7. **Complete Asset Router reachability check** (Task 2 carried forward)
8. **Complete Phaser iframe embed** (Task 3 carried forward)
9. **Implement real `boot_phaser_headless`** — current stub always passes

---

## Open Questions

- Does Learn's output actually feed the conductor's build prompts? Zero memory imports found in `builder.py`/`decomposer.py`. CC7 in the CC0-9 plan was designed to answer this.
- Is `auto_approve=True` set in any default configuration, or only reachable via explicit API call?
- What is the exact patch budget per unit per tier? The budget exhaustion pattern suggests it may be too low for complex service units even with correct prompts.
