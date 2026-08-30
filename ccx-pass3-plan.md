# CCX Pass 3 — Plan Document
**Auditor:** DeepSeek V4 Flash 0731 (Sonnet role)
**Date:** August 8, 2026
**Codebase:** `/home/prosper/Desktop/Prosper/artifacts/prosper-backend/`

---

## State Entering This Session

CCX pass 2 shipped the following fixes:
- Job store error: fixed
- JSON array/object parser brittle crash: fixed (`_extract_json_and_files` now coerces list → dict)
- `gate.py` tri-state: approve / reject / park
- `queue.py` honors park → AWAITING_REVIEW
- `verify_l2.py` ADVISORY_FAIL for artifact units
- Tier propagated through `UnitBuildResult`

**Confirmed working:** Conductor produces real code. A 7-unit Phaser game with auth, RBAC, Docker Compose was built. Units correctly park at AWAITING_REVIEW when verification fails — that is correct behavior.

**Known gaps entering this session (in priority order):**
1. L3/L4 never called — `run_post_merge_verification` has zero callers, L4 is a lambda stub
2. Base generation quality — code units exhaust L1/L2 patch budgets (separate concern, not this session)
3. In-browser player not built
4. Asset router reachability unconfirmed

---

## Task 1 — Wire L3/L4 (HIGHEST PRIORITY)

The L1-L4 verifier stack is Prosper's core differentiator. L1 and L2 run per-unit. L3 and L4 are supposed to run post-merge on the integrated output. Right now they don't run at all.

### What to do

**Step 1 — Confirm the gap**
1. Read `conductor/verification_wiring.py` in full.
2. Search the entire codebase for all callers of `run_post_merge_verification`. Confirm it has zero callers.
3. Read `conductor/verify_l4.py` in full. Confirm L4 is a lambda stub or otherwise not implemented.
4. Read `conductor/integrator.py` — this is where the multi-service merge happens and where L3/L4 should be called after merge completes.
5. Document exactly what exists vs what's missing before writing any code.

**Step 2 — Wire L3**
1. Identify where in `conductor/integrator.py` (or `conductor/builder.py`) the merge completes and output files are finalized.
2. Call `run_post_merge_verification(job, units, output_dir)` immediately after merge, passing the job record, all built units, and the output directory.
3. Handle the result: if L3 fails for Tier ≥2, the job fails hard. For Tier 0-1, advisory only — log and continue.
4. Persist the L3 result to `VerificationRecord` via `transition()` guard — never set state directly.

**Step 3 — Wire L4**
1. Read `conductor/verify_l4.py`. If it's a stub, implement it minimally but correctly:
   - Strip comments from code before judge sees it
   - Call the judge model (must be different from builder model — enforce this)
   - Rubric-locked JSON scorecard output only — no free text
   - Quorum: 3 calls, majority verdict, 2/3 split → escalate to Gate, never auto-approve
   - Content-hash cache: same input_hash reuses cached verdict
2. Call L4 after L3 completes and L3 passed (or was advisory).
3. Gate behavior: soft for Tier ≤2 (advisory), hard for Tier 3-4 (quorum enforced).
4. Persist L4 result to `VerificationRecord`.

**Step 4 — Test**
1. Submit a Tier 0 build. Confirm L3 runs post-merge. Confirm L4 runs after L3.
2. Submit a Tier 2 build. Confirm L3 failure hard-stops the job.
3. Confirm `VerificationRecord` on disk at `data/verification/{unit_id}/{input_hash}.json` contains L3 and L4 results.
4. Run full test suite. All previously passing tests must still pass.

**Report:** L3 wired ✅/❌, L4 implemented and wired ✅/❌, tier gating correct ✅/❌, records persisted ✅/❌, test results.

---

## Task 2 — Confirm Asset Router Reachability

CC5 built the asset router (`conductor/asset_fetcher/`) and registered it against CC0's `register_asset_router()` hook. This has never been confirmed to actually fire during a real build.

### What to do
1. Read `conductor/asset_fetcher/asset_router.py` and confirm `register_asset_router()` is called at import time.
2. Trace the import chain: is `asset_router.py` actually imported anywhere in the build startup path? Check `main.py`, `app.py`, or wherever FastAPI initializes.
3. If it is imported: submit a build with assets in the spec and confirm the asset router fires. Check logs for asset fetcher activity.
4. If it is NOT imported: add the import to the correct startup file so it registers.
5. Check `data/asset_cache/` — does it exist and does it populate during a build?
6. Check `ASSET_CREDITS.md` — does it get written to the build output?

**Report:** asset router imported at startup ✅/❌, fires during build ✅/❌, cache populates ✅/❌, ASSET_CREDITS.md written ✅/❌. If not imported, document what was added and where.

---

## Task 3 — In-Browser Player (Phaser only — Godot skipped this session)

Godot export templates are present (`~/.local/share/godot/export_templates/4.3.stable/templates.tpz`) but extraction failed last session. Skip Godot entirely this session.

### Task 3A — Phaser iframe embed

1. Locate the Files page frontend code (likely under `ui/` or `frontend/`).
2. Find where build output files are listed and the download link is rendered.
3. Add logic: when `platform === 'phaser'` (or the build job's platform field indicates Phaser) and `index.html` exists in the build output directory:
   - Render an iframe pointing to the served `index.html`
   - Sandbox attributes: `allow-scripts allow-same-origin`
4. Confirm the backend serves the build output directory as static files. If not, add a FastAPI `StaticFiles` mount for the output directory.
5. Test with a real Phaser build output. Confirm the iframe renders and the game is playable.

**Report:** static serve route confirmed ✅/❌, iframe renders ✅/❌, game playable in browser ✅/❌.

### Task 3B — Godot (document only)

1. Confirm `templates.tpz` is at `~/.local/share/godot/export_templates/4.3.stable/`.
2. Document the extraction failure from last session.
3. Document exactly what the user needs to do to extract the web templates manually (GUI or alternative tool).
4. Do not attempt extraction again this session.

---

## Task 4 — Platform Mislabeling Fix

CCX pass 2 identified that `_decompose` hardcodes `platform="godot"` so every build — even Phaser+JS requests — gets Godot-stamped units. This means generated files won't match the requested platform.

### What to do
1. Find `_decompose` in `conductor/decomposer.py`. Locate the hardcoded `platform="godot"`.
2. Replace with the platform from the incoming `GameBuildJob` or `GameSpecIR` — whatever field carries the user's requested platform.
3. Verify the platform flows correctly through to `GameSystemUnit.platform` for every unit.
4. Submit a Phaser build and confirm units are stamped `platform="phaser+js"` not `platform="godot"`.
5. Submit a Roblox build and confirm units are stamped `platform="roblox+lua"`.

**Report:** hardcoded platform found at line ✅, fix applied ✅/❌, Phaser build stamped correctly ✅/❌, Roblox build stamped correctly ✅/❌.

---

## After All Tasks — Final Report

Write `ccx-pass3-final-report.md` in the project root containing:

1. **Task 1 — L3/L4 Wiring**
   - L3 wired and firing post-merge ✅/❌
   - L4 implemented and wired ✅/❌
   - Tier gating correct ✅/❌
   - VerificationRecords persisted to disk ✅/❌
   - Test results (pass/fail/skip counts)

2. **Task 2 — Asset Router**
   - Imported at startup ✅/❌
   - Fires during build ✅/❌
   - Cache populates ✅/❌
   - ASSET_CREDITS.md written ✅/❌

3. **Task 3 — In-Browser Player**
   - Phaser static serve route ✅/❌
   - Phaser iframe renders and playable ✅/❌
   - Godot: extraction status and what user needs to do

4. **Task 4 — Platform Mislabeling**
   - Fix applied ✅/❌
   - Phaser and Roblox builds stamped correctly ✅/❌

5. **Full test suite result**
   - Command run
   - Pass / fail / skip counts
   - Any new failures and cause

6. **Open issues**
   - Anything discovered not in scope
   - Severity: blocking / non-blocking

---

## Rules for This Session

- Fix root causes, not symptoms.
- Do not mark a task done unless verified working with a real build or real route call.
- Do not break any previously passing tests.
- L3/L4 wiring is the most critical task — if context runs low, complete Task 1 before anything else.
- Read code before writing fixes.
- Platform mislabeling fix (Task 4) must be confirmed with real build submissions, not just code inspection.
