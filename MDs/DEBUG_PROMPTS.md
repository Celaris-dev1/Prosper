# Prosper Full-System Debug — Prompt Sequence

Paste `.clinerules` into your project root first (Cline loads it
automatically as standing context). Then paste these six prompts one at a
time, in order, into the same Cline session — each depends on the outputs
of the ones before it.

---

## PROMPT 1 — Full Analysis

If PROSPER_ANALYSIS.md and DEBUG_PLAN.md already exist, read them and resume
from where they left off instead of redoing this analysis. Otherwise, read
the entire codebase and produce PROSPER_ANALYSIS.md covering:

1. A real module map for core/, routes/, memory/, and conductor/ — based on
   actually reading the code, not inferring from filenames.
2. A real call graph: which routes call which core modules, how memory/ is
   actually invoked, and exactly how the LLM provider chain (core/llm.py,
   core/llm_provider.py, core/cost_router.py) is wired into the rest of the
   system.
3. Specifically investigate and confirm or correct these known findings —
   actually trace and verify each, don't just restate them:
   - a) Three possibly-overlapping orchestration systems: (i)
     core/foreman.py + core/autonomous.py + core/builder.py +
     core/verifier.py + core/team_network.py, wired via main.py and
     routes/build.py + routes/autonomous.py; (ii) the conductor/ package,
     wired via routes/conductor_api.py and routes/conductor_gui.py; (iii)
     the game-specific pipeline in routes/game.py. Determine real overlap,
     whether any is dead/legacy code, and which (if any) is primary.
   - b) core/license_system.py, core/license_validator.py, and
     core/license_verifier.py do not appear to reference Stripe or the
     pricing tiers in routes/payments.py. Confirm whether license
     enforcement is actually connected to payment.
   - c) There is no test suite for Prosper's own source code (no tests/
     directory, no pytest/unittest usage) despite core/verifier.py running
     real pytest/npm test against GENERATED projects. Confirm this is
     still true.
4. Dependency tiers: group all files into an ordered debugging sequence,
   least-dependent first, most cross-cutting last.
5. Write DEBUG_PLAN.md: staged checkpoints per tier, a test input per
   checkpoint, and real execution-based pass/fail criteria.

Flag your own confidence level on anything you couldn't fully verify by
reading the code. Analysis only — no fixing yet.

---

## PROMPT 2 — Infrastructure Tier

Scope: core/llm.py, core/llm_provider.py, core/cost_router.py, the job
queue, Redis/REDIS_DISABLED behavior, core/sandbox.py,
core/hallucination_guard.py, core/api_keys_manager.py. Pure-Python, no
heavy install needed — verify fully, don't defer any of this tier.

- Send one real call through the LLM provider chain, confirm which
  provider actually serves it.
- Force a failure on the primary (bad key/unreachable endpoint), confirm
  fallback genuinely engages — report the real provider that served the
  retry.
- Confirm REDIS_DISABLED lets the app run cleanly without Redis present,
  not silently retry/timeout.
- Confirm sandbox.py's bubblewrap isolation actually engages, not just the
  subprocess fallback.
- Run hallucination_guard.py against content with a known factual error,
  confirm it flags it.
- Confirm api_keys_manager.py can store, retrieve, and use a key end to end.

Commit to git after each subsystem passes, naming what was verified.

---

## PROMPT 3 — Memory System Tier

Scope: all 15 files in memory/ (semantic, graph, temporal_ranker, hybrid,
forget, layer1/2/3, decay_cron, contradiction_resolver, scorer, retrieval,
skill, graph_store, vector_store). Pure-Python — verify fully, don't defer.

Run a real sequence: write a memory, retrieve and confirm it matches, write
a contradicting memory, confirm contradiction_resolver.py detects/handles
it. Run decay_cron.py on a fast-forwarded timestamp, confirm it actually
prunes/decays something. Spot-check temporal_ranker.py and scorer.py with a
real retrieval query. Report honestly if any part is a no-op despite its
name. Commit to git once this tier passes.

---

## PROMPT 4 — Orchestration Tier

Read PROSPER_ANALYSIS.md, DEBUG_PLAN.md, and DEBUG_LOG.md first, confirm
what's already passed. Scope: core/foreman.py, core/autonomous.py,
core/builder.py, core/verifier.py, core/team_network.py, and the full
conductor/ package (models, decomposer, builder, integrator, stitcher,
gate, queue, state, cli).

Run one simple non-game spec (e.g. "build a basic REST API with one GET
endpoint returning JSON") through each system's real entry point
independently: routes/build.py's /build/start, routes/autonomous.py's
/autonomous/task, and routes/conductor_api.py's equivalent. Confirm each
produces real files on disk, not just a job ID. Report honestly whether
"generalizes beyond games" holds in practice, which system works best, and
whether the others are redundant/legacy. Defer only specific steps needing
uninstalled dependencies, not the whole tier. Commit to git after.

---

## PROMPT 5 — Reliability Tier

Scope: core/deadlock_detector.py, core/distributed_lock.py,
core/fault_isolator.py, core/graceful_degradation.py. Pure-Python — verify
fully, don't defer.

Force the actual failure condition each is designed to catch:
- deadlock_detector.py: create a real circular wait, confirm it detects
  and resolves the cycle rather than hanging.
- distributed_lock.py: simulate two competing lock requests, confirm a
  conflict is actually prevented.
- fault_isolator.py: simulate one worker stage failing mid-job, confirm
  isolation and correct merging of successful stages.
- graceful_degradation.py: force the primary path to fail, confirm the
  fallback cache/model chain engages and health_check reports correctly.

Report honestly whether each behaves as designed under real forced failure.
Commit to git after this tier.

---

## PROMPT 6 — Payments/License + Routes Sweep + Handoff

**Payments/license:** Confirm exactly what routes/payments.py's Stripe
webhook does on a successful payment — mock a realistic payload if live
testing isn't possible. Confirm whether core/license_system.py,
license_validator.py, or license_verifier.py are called in that flow.
Report plainly whether payment genuinely gates access, or whether these
are disconnected systems.

**Routes sweep:** For all untouched routes (~50 files), confirm each
imports cleanly and, where feasible, hit each endpoint with a minimal real
request confirming it returns something other than an unhandled 500.
Breadth pass, not deep debugging. Defer routes needing uninstalled heavy
dependencies.

**Handoff:** Produce DEFERRED_ITEMS.md listing every deferred item across
the whole session, with enough detail (what was verified statically, what
needs real runtime, expected fix) that a session on the AMD Developer Cloud
instance can pick up each item directly without re-diagnosing from scratch.
