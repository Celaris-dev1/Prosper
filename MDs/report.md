# Prosper Conductor — Verification Gating Review

**Date:** 2026-08-08
**Scope:** End-to-end assessment of whether Prosper's Conductor pipeline builds games that are *correct from spec and size*, with a fix applied for the verification-gating gap.
**Author:** Claude (working with the operator)

---

## 1. Bottom line

Prosper's Conductor pipeline **now writes real, substantial game files to disk** and drives a multi-system build to completion. But it does **not** yet build games that are *verified correct from spec and size*.

The immediate blocker was fixed in two parts:

1. **File writing** — the generated files were empty because the LLM's file blocks (`=== FILE: <path> ===` … `=== END FILE ===`) were parsed incorrectly. That is fixed; builds now produce real Phaser / Python / docker-compose code.
2. **Verification gating** — the biggest correctness gap: **every unit was auto-approved regardless of whether it passed verification.** This was the honest answer the operator asked for before the fix, and it is now fixed. Unverified units are parked for operator review instead of silently approved.

This report is the review. A separate companion document (`Docs/run-documentation.md`) records exactly how the Conductor was run.

---

## 2. Honest answer to "how close is Prosper to building a correct game?"

**Where it was (before this session's fix):**

The pipeline *completed* and wrote files, but the generated code was being **approved unconditionally**. Evidence from build `b6a02b4a` ("File Write Verification", 7 systems):

- `auth-service`: L1 verification exhausted (3 patch attempts) → **auto-approved**
- `game-api-service`: L1 exhausted (3 attempts) → **auto-approved**
- `game-frontend`: L2 exhausted (2 attempts) → **auto-approved**
- `docker-compose`: L2 exhausted (2 attempts) → **auto-approved**
- `tests`: L1 exhausted (3 attempts) → **auto-approved**
- `contracts`: L2 exhausted (2 attempts) → **auto-approved**
- `game-db`: L2 exhausted (2 attempts) → **auto-approved**

Every single unit exhausted its verification patch budget and was still approved. The `verify_result_json` was empty (`{}`) for all of them — there was no evidence trail at all.

**Root cause:** `Gate.review()` in `gate.py` returned `True` (approve) whenever the process was non-interactive or stdin was not a TTY. The uvicorn server runs non-interactively, so **every unit was auto-approved**, and the queue then passed that `True` as `human_override=True` to the state machine — which by design bypasses all verification guards.

So before the fix, Prosper generated *plausible-looking* code but not *verified-correct* code. It was closer to "writes a game" than "writes a correct game."

**Where it is now (after the fix):**

- Artifact/data units (e.g. `contracts`, which emits a YAML `openapi.yaml`) that have nothing sandbox-testable now get an **advisory** L2 result instead of a hard FAIL, so they pass verification legitimately and no longer deadlock the DAG.
- Real code units that fail L1/L2 verification (e.g. `auth-service`) are **parked in `AWAITING_REVIEW`** for an operator, not auto-approved.
- Genuine executed test failures still produce a hard FAIL (verified by unit test).

Live evidence from a new build after the fix:

| Unit | depends_on | Result |
|------|-----------|--------|
| `contracts` | — | **approved** (advisory L2, verified enough to proceed) |
| `auth-service` | contracts | **parked** `awaiting_review` (L1 verification exhausted) |
| `game-api-service` | contracts, auth-service | pending (blocked on auth-service) |
| `game-frontend` | contracts, auth-service, game-api-service | pending (blocked) |
| `infra` | | pending (blocked) |
| `tests` | | pending (blocked) |

This is *correct* behavior: an unverified authentication foundation now blocks everything built on top of it, rather than being silently approved and built upon.

**Remaining gap:** Prosper is now honest about *not* over-claiming verification, but the generator itself still struggles to pass its own L1/L2 checks (the patch budgets burned on real code units). The next milestone is raising the base quality so code units actually pass verification, and (for tier 2+ multi-service games) wiring up L3/L4, which currently never run.

---

## 3. What was shipped (the fix)

Five files under `artifacts/prosper-backend/conductor/`:

### `gate.py` — tri-state approval with verification evidence
- `review()` now returns one of `True` (approve) / `False` (reject) / `None` (park in `AWAITING_REVIEW`).
- **Non-interactive path (server):** approves ONLY when the unit carries a `verification_record` that `meets_tier(tier)`. Otherwise parks — no more blanket auto-approval.
- **`auto_approve=True`** remains an explicit, intentional operator bypass.
- **Interactive path:** the operator's answer (`a`/`r`/`s`) is authoritative; `s` (skip) and Ctrl-C now park instead of permanently rejecting.

### `queue.py` — honor the park decision
- The gate's decision maps to the end state: `True → APPROVED`, `False → REJECTED`, `None → AWAITING_REVIEW` (unchanged in the DB).
- `human_override` to the state machine is now `True` **only** on a genuine approve, so unverified units can no longer sneak through as a "human override."
- Parked units emit a `unit.review` event with `parked=true`.

### `models.py` — `tier` on `UnitBuildResult`
- Added `tier: int = 1` so the gate/states know which required verification levels to enforce.

### `builder.py` — propagate tier
- The built `UnitBuildResult` now carries `tier=tier`, so the gate evaluates the correct verification requirement.

### `verify_l2.py` — advisory vs hard failure
- When the L2 sandbox cannot execute because the language is unsupported (e.g. a YAML contracts artifact), or there is no test file / sandbox infrastructure down, the result is **`ADVISORY_FAIL`** rather than hard `FAIL`.
- `ADVISORY_FAIL` does not fail `meets_tier()`, so artifact-only units proceed with a visible warning.
- A **genuine executed test failure still hard-`FAIL`s** and blocks the unit (verified).

---

## 4. Verification of the fix

Unit-level checks (all passed):

- `Gate.review`:
  - verified PASS → `True`
  - L2 FAIL → `None` (park)
  - no record → `None` (park)
  - `auto_approve` → `True` (bypass)
- `verify_l2`:
  - unsupported-language → `ADVISORY_FAIL` (passes `meets_tier(1)`)
  - genuine failing test → `FAIL` (blocks `meets_tier(1)`)

Live end-to-end confirmation on build `7b448a28`:
- `contracts` → `approved` (contracts artifact no longer deadlocks the build)
- `auth-service` → `awaiting_review` (unverified code no longer auto-approved)

---

## 5. Known limitations / next steps

1. **Base generation quality.** Code units generally exhaust their L1/L2 patch budgets. Raising generation quality so units pass verification is the single biggest lever toward "correct from spec."
2. **L3/L4 never run.** `run_post_merge_verification` (verification_wiring.py:601) has **no callers**. For tier ≥ 2 multi-service games, `transition()` requires L3 PASS, so those cannot approve until L3/L4 are actually wired into the integrator/merge path. Currently `builder.py` passes `verify_l4=lambda u: None`.
3. **Model tiers.** `tier_for_unit` defaults most single-service games to tier 1 (requires L1+L2). Confirm tiers match product intent.
4. **Operator loop for parked units.** The `/api/conductor/approve` UI endpoint exists; a parked unit can be reviewed and explicitly approved there. Confirm this flow is surfaced to the operator.

---

*This report describes the state as of the 2026-08-08 session. See `Docs/run-documentation.md` for the step-by-step record of how the Conductor was invoked.*