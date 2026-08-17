# Prosper Debug Plan (Verified Basis)

## Overview
Staged checkpoints, ordered least-dependent to most cross-cutting, based on
PROSPER_ANALYSIS.md's confirmed findings. Each checkpoint requires REAL
execution — actual commands run, actual output observed — not reasoning
about expected behavior. Distinguish clearly between a checkpoint FAILING
(crashed, threw an error) and SILENTLY SOFT-FAILING (ran without error but
didn't do what it claims) — both matter, they are different problems.

Dependency-free tiers (pure Python, no heavy install needed) come first and
should never be deferred, regardless of environment. Tiers needing Godot,
Roblox toolchain, or Docker builds are marked DEFER-ELIGIBLE if the current
environment can't install those.

---

## TIER 1 — Infrastructure (pure-Python, do not defer)
Scope: `core/llm.py`, `core/llm_provider.py`, `core/cost_router.py`, the job
queue, Redis/`REDIS_DISABLED` behavior, `core/sandbox.py`,
`core/hallucination_guard.py`, `core/api_keys_manager.py`.

1. **LLM Provider Chain**
   - Test: send one real call through the chain.
   - Pass/Fail: confirm which provider actually serves it — report the real
     name, not an assumption.
2. **Provider Fallback**
   - Test: force a failure on the primary (bad key/unreachable endpoint).
   - Pass/Fail: confirm fallback genuinely engages; report which provider
     served the retry.
3. **Redis Disabled Behavior**
   - Test: run the app with `REDIS_DISABLED=true` and no Redis present.
   - Pass/Fail: app runs cleanly with no retries/timeouts, vs. silently
     hanging waiting for a connection.
4. **Sandbox Isolation**
   - Test: run `sandbox.py` on a real command.
   - Pass/Fail: confirm bubblewrap isolation actually engages (check process
     tree / confirm namespace isolation), not just that the subprocess
     fallback silently ran instead.
5. **Hallucination Guard**
   - Test: run it against content containing one deliberately false fact.
   - Pass/Fail: confirm it actually flags the false content — not just that
     it returns without error.
6. **API Key Manager**
   - Test: store a key, retrieve it, use it in a real call.
   - Pass/Fail: full round trip works, not just the store step.

---

## TIER 2 — Memory System (pure-Python, do not defer)
Scope: all 15 files in `memory/`.

1. **Write/Retrieve**: write a memory, retrieve it, confirm content matches exactly.
2. **Contradiction**: write a second memory directly contradicting the
   first. Pass/Fail: `contradiction_resolver.py` detects and handles it —
   not silently stores both unresolved.
3. **Decay**: run `decay_cron.py` against a real or fast-forwarded
   timestamp. Pass/Fail: something is actually pruned/decayed, not a no-op.
4. **Ranking/Scoring**: run a real retrieval query through
   `temporal_ranker.py` and `scorer.py`. Pass/Fail: output changes based on
   real input, not a static/default value.

---

## TIER 3 — Orchestration (highest-priority open question — do not skip)
Scope: `core/foreman.py`, `core/autonomous.py`, `core/builder.py`,
`core/verifier.py`, `core/team_network.py`, and the full `conductor/` package.

1. **System A Test**: submit one simple non-game spec (e.g. "a REST API
   with one GET endpoint returning JSON") via `routes/build.py`'s
   `/build/start`. Pass/Fail: real files produced on disk, not just a job ID.
2. **System A (Autonomous) Test**: same spec via `routes/autonomous.py`'s
   `/autonomous/task`. Same pass/fail criteria.
3. **System B Test**: same spec via `routes/conductor_api.py`'s equivalent
   endpoint. Same pass/fail criteria. Confirm the mandatory
   `security-contracts` unit actually gets injected into the plan.
4. **Comparison**: report honestly which system(s) actually produced working
   output, which failed, and whether one is clearly redundant/legacy based
   on real behavior (not just code structure). This is the test for whether
   "generalizes beyond games" is true in practice.
5. If any step needs an uninstalled dependency, defer only that specific
   step — log exactly what's missing — not the whole tier.

---

## TIER 4 — Reliability (pure-Python, do not defer)
Scope: `core/deadlock_detector.py`, `core/distributed_lock.py`,
`core/fault_isolator.py`, `core/graceful_degradation.py`.

1. **Deadlock Detector**: create a real circular wait (two simulated jobs
   each waiting on a resource the other holds). Pass/Fail: cycle detected
   and resolved, not hung indefinitely.
2. **Distributed Lock**: simulate two competing lock requests on the same
   resource. Pass/Fail: conflict actually prevented, not both granted.
3. **Fault Isolator**: simulate one worker stage failing mid-job. Pass/Fail:
   failure isolated, successful stages still merged correctly.
4. **Graceful Degradation**: force the primary path to fail (simulate
   unreachable model/service). Pass/Fail: fallback cache/model chain
   engages, and `health_check` reports the degraded state correctly.

---

## TIER 5 — Payments/License Reconciliation
1. Mock a realistic Stripe webhook payload for `routes/payments.py`.
   Pass/Fail: trace exactly what happens — confirm whether
   `license_system.py`/`license_validator.py`/`license_verifier.py` are
   called anywhere in that flow. Report the true current behavior plainly,
   don't assume a fix is needed.

## TIER 6 — Routes Sweep (breadth, not depth)
1. For all untouched routes (~50 files not covered above): confirm each
   imports cleanly. Where feasible, hit each with a minimal real request.
   Pass/Fail: returns something other than an unhandled 500. Flag anything
   alarming rather than deep-debugging every route in this pass.

## TEST CONCEPTS (use consistently across Tiers 7 and 8)
Pick one concrete game idea per platform and use the SAME one for every
checkpoint in that tier, so results are comparable. Suggested:
- **Godot test concept**: "A 2D platformer where the player double-jumps,
  collects coins, and fights one enemy type with a health bar."
- **Roblox test concept**: "A Roblox obby with checkpoints, a coin
  currency saved via DataStore, and a leaderboard."
Do not change the concept mid-tier — if a checkpoint fails, fix and re-run
against the SAME concept, don't switch to an easier one.

## TIER 7 — Godot Pipeline Full Re-Verification (RUN ON AMD INSTANCE)
This tier was previously blocked locally by lack of an installable Godot
binary. On the AMD Developer Cloud instance, install Godot (headless build)
and re-run the FULL single-player chain for real, not statically:

1. **Full chain, real test concept**: parse_game_description → DesignSubagent
   → generate_test_plan → generate_game_scaffold_prompt (confirm
   research_mechanics_with_mcp returns real research, not a silent "") →
   llm_call → GameStitcher.extract_files_from_builder_output →
   augment_godot_build (confirm tscn_parser parses real .tscn output cleanly;
   confirm godot_error_loop's `_headless_check()` actually launches Godot
   headless and reads real output, not a mock).
2. **Deliberate break**: introduce one real syntax error into a generated
   Godot file. Confirm godot_error_loop detects it via a REAL headless run
   (not the static check used locally), classifies it, and patches it, then
   re-verifies with another real headless run.
3. **GameVerifier full pass**: confirm `godot_test_driver.py` and
   `godot_command_dispatcher.py` actually connect to a live Godot instance
   over websocket and can open a scene / take a screenshot for real.
4. **Final gate**: one real end-to-end build, start to finish, producing a
   Godot project that is actually opened in the Godot editor (or imported)
   to confirm it's genuinely valid, not just "a folder of files exists."

## TIER 8 — Roblox Pipeline Full Re-Verification (RUN ON AMD INSTANCE)
Same pipeline as Tier 7 (shares `_run_game_build`), branch on
`platform == "roblox+lua"`. Re-run with the Roblox toolchain (Rojo) actually
installed:

1. Confirm `augment_roblox_build` real output: DataStore files genuinely
   injected via `roblox_datastore_architect.py`; monetization files injected
   via `roblox_monetization_manager.py` if `spec["monetization"]` is set;
   anticheat generated for multiplayer specs.
2. Confirm the TestEZ spec file (`tests/GameTests.spec.lua`) is real and
   actually runnable — install TestEZ if needed and run it for real, not
   just confirm the file was written.
3. Confirm whether `ROBLOX_API_KEY` is configured for this session. If yes,
   test real `roblox_client.py` publish behavior
   (`publish_place`/`list_places`) against a real or sandbox Roblox
   account. If no (as currently), confirm the graceful-degradation path
   (Rojo project ready for manual import) still produces a genuinely valid,
   importable project — open it in Rojo/Studio to confirm.
4. **Do not skip this tier or treat prior local verification as sufficient**
   — the local session deferred all real Godot/Roblox execution due to
   missing dependencies. Everything claimed "working" for these two
   pipelines before the AMD instance was based on partial/static checks
   only, not full real execution with the actual engine/toolchain present.
5. **Final gate**: one real, complete, unattended end-to-end build using the
   Roblox test concept above — start to finish, zero manual intervention —
   producing either a real published Roblox place (if `ROBLOX_API_KEY` is
   configured) or a real Rojo project that is actually opened in Roblox
   Studio via `rojo build`/`rojo serve` to confirm it imports cleanly and
   is genuinely playable, not just "files exist on disk." This mirrors
   Tier 7's final gate — do not consider the Roblox pipeline verified
   without this step.

## TIER 9 — Other Deferred/DEFER-ELIGIBLE items
- `core/verifier.py`'s INSTALL/SMOKE/TESTS/BROWSER layers for the generic
  (non-game) orchestration systems (require real `pip install`/`npm install`/
  browser automation) — re-run for real once dependencies are installable.
- MMO pipeline real execution (game-specific; lower priority given no
  self-healing exists there regardless of environment).

## TIER 10 — MMO Pipeline Verification (RUN ON AMD INSTANCE, optional/stretch)
Separate route (`routes/game_conductor_mmo.py`), NOT the same pipeline as
Tiers 7/8. Confirmed in PROSPER_ANALYSIS.md: this pipeline has NO
self-healing loop — five systems run in parallel via `asyncio.gather` with
no verify-then-patch cycle. Treat this tier as lower priority than 7/8;
only run if time remains before the deadline.

**Test concept**: "A simple multiplayer arena game with a shared economy,
one basic zone, and player-vs-player combat."

1. **Parse/Profile**: `parse_gdd` produces a valid `GDDBuildSpec`;
   `profile_from_gdd` produces a genre profile from it. Confirm real output,
   not defaults.
2. **Individual systems, in isolation** (not yet parallel): run each of the
   five separately — `generate_backend` (`core/mmo_backend_generator.py`),
   `plan_ui_architecture` (`core/game_ui_architect.py`),
   `generate_godot_project` (`core/godot_generator.py` — note: this is the
   ONLY route that actually calls this file, per PROSPER_ANALYSIS.md),
   `validate_balance` (`core/game_balance_validator.py`),
   `simulate_economy` (`core/economy_simulator.py`). Confirm real output
   for each, not just "no exception."
3. **Parallel run**: run all five together via the real `asyncio.gather`
   call as the route does it. Confirm results match the isolated runs from
   step 2 — parallel execution can surface race conditions isolated tests
   won't catch.
4. **Forced failure, no self-healing expected**: deliberately make one
   system (e.g. `generate_godot_project`) fail. Document precisely what
   happens to the other four results and the job status — job marked
   failed? Partial zip still produced? Silent? This is confirming and
   documenting a known real gap, not fixing it unless separately instructed.
5. **Stitch**: `stitch_project` (`core/game_stitcher_mmo.py`) assembles all
   outputs into one real zip.
6. **Final gate**: one real, complete, unattended end-to-end run using the
   test concept above, producing one real downloadable zip. Open/inspect at
   least one file from each of the five systems (backend, UI, godot files,
   balance report, economy report) to confirm real content, not stubs.

## HANDOFF
Produce `DEFERRED_ITEMS.md` listing every item marked deferred, with enough
detail (what was verified statically, what needs real runtime, expected fix)
that a session on the AMD Developer Cloud instance can pick up each item
directly without re-diagnosing from scratch.
