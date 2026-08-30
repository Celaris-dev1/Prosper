# Live Functionality Check — Post-Implementation Verification
## Drop-in prompt set for CC0-CC5 (original) and CC0-V2 through CC5-V2 (redesign). Run against the real, running system — not mocks, not stubs.

---

## What this is

Every CC instance so far has proven its work with unit tests against mocked dependencies. That proves the code is internally correct. It does not prove the code works when wired into the real, running Prosper system — real database, real LLM calls, real file system, real other-CC output instead of stubs.

This document is what you paste into each already-completed instance once all of them report done. Each instance re-opens, runs a **live check** against the actual codebase as it exists right now — no mocks — and reports back pass/fail with real evidence. This is not a rebuild. It is a proof pass.

**Run order:** paste the "Universal Preamble" into every instance first. Then paste each instance's specific block into the matching CC.

---

## Universal Preamble — paste into every instance before its specific block

> This is a live functionality check, not a rebuild. Do not rewrite anything unless this check finds an actual bug — if it finds one, fix it minimally and re-run this same check to confirm the fix, then stop.
>
> You are checking your own part of the codebase **as it is actually running right now**, against the real merged codebase — not against mocks or stubs you wrote during development. If a stub you built for isolation is still in place where real code should now be wired in, that is itself a bug to report and fix.
>
> For each check below: run it for real (actual command, actual LLM call, actual file on disk), capture the actual output, and report PASS/FAIL with the evidence attached — not "this should work" reasoning. If you cannot run a check because a dependency from another CC isn't wired in yet, report it as BLOCKED with the specific missing piece named, not as PASS.
>
> Write your results to `data/live_check/{your_cc_id}_report.md` in this format:
> ```
> ## {CC_ID} Live Check — {timestamp}
> - [PASS/FAIL/BLOCKED] {check name}: {one line evidence}
> ```
> When done, print the full report and stop.

---

# CC0 — Conductor Merge Live Check

> Confirm the merged conductor actually runs as one system, not three.
>
> 1. Start the real conductor via `/game/conductor/v2/start` with a genuinely small game description ("simple platformer, 2 enemy types, phaser+js"). Do not mock the LLM call — let it actually build.
> 2. Poll `/game/conductor/v2/{job_id}` until the job reaches a terminal state or 10 minutes elapse, whichever first.
> 3. Confirm at least one unit reached `AWAITING_REVIEW` or `APPROVED` with a real `GameVerifier` result attached (not empty, not mocked) — check the actual DB row.
> 4. Confirm the three old routes (`/game/build`, `/game/conductor`, `/game/mmo-conductor`) still respond 200 on their list/status endpoints — hit them for real, don't assume.
> 5. Confirm `register_asset_router` hook exists in the running `game_asset_pipeline.py` and is importable — `python3 -c "from core.game_asset_pipeline import register_asset_router"` — actually run this, don't just read the file.
> 6. If CC5's asset router is already wired (check `conductor/asset_fetcher/__init__.py` exists), confirm calling `_asset_router` with a known entity (`"frigate"`) returns something other than an unhandled exception.

---

# CC1 — Foundation (IR Schema + Domain Registry) Live Check

> Confirm the spec extractor produces IR that the rest of the pipeline can actually consume.
>
> 1. Run `spec_extractor.py` against the real Celaris.txt file on disk (not a fixture) — actually invoke it, capture real LLM output.
> 2. Load the resulting IR and validate it against `game_spec_schema.json` using a real JSON Schema validator — not a hand-rolled check.
> 3. Confirm all 21 domain YAML files load without error via the real domain registry loader — `for f in domain_registry/*.yaml: yaml.safe_load(open(f))`.
> 4. Confirm the IR produced for Celaris actually contains `intelligence` and `fitting` domains — grep the real output JSON, don't assume from the code.
> 5. Feed the real IR output into CC2's `GameDecomposer.decompose()` if it's available in the running codebase. If CC2's decomposer rejects the IR shape, that is a live integration bug — report the exact mismatch (field name, type) with both sides shown.

---

# CC2 — Decomposer + RTS Systems Live Check

> Confirm the decomposer produces units the real builder can consume, using real IR from CC1 — not a hand-built fixture.
>
> 1. Take CC1's actual IR output from its live check (or run `spec_extractor.py` again if unavailable) and feed it into the real `GameDecomposer.decompose()`.
> 2. Confirm the returned unit list is a valid topological order — no unit appears before something it `depends_on`.
> 3. For the Celaris IR specifically, confirm all 10 mandatory RTS units are present in the real output, not just in a test fixture.
> 4. Confirm `service_decomposer.py` actually splits units into the 4 correct `platform_layer` values (Battlefield/Archives/Vault/Lab) when given the real Celaris IR — check the actual field values on real unit objects, not asserted expectations.
> 5. If CC0's `GameSystemUnit` (or `GameSystemUnit` from CC0-V2 if the redesign is merged) is now the real type flowing through the system, confirm your decomposer emits that exact type — not a look-alike dict — by checking `isinstance()` on the real output.

---

# CC3 — Contract Layer + Patch Loop Live Check

> Confirm the patch loop and verifiers run against real generated code, not synthetic failures.
>
> 1. Take a real unit from CC2's live decomposition output and run it through the real `UnitBuilder.build()` — actual LLM call, actual file writes to disk.
> 2. Confirm `contract_extractor.py` extracts real contracts from the real generated files — open the actual extracted contract file and confirm it's non-empty and well-formed.
> 3. Deliberately corrupt one real generated file (introduce a syntax error) and confirm the real patch loop detects it and attempts a real patch — watch the actual LLM call happen, don't mock it.
> 4. If `l4_open_world.py` or `l4_rts.py` are wired into the real verifier dispatch, run one of them against a real built unit of the matching genre and confirm it produces a real `GameVerifyResult`, not an exception.
> 5. If `l3_cross_service.py` is wired in, boot two real services from a real multi-service build (even a minimal 2-service test spec) and confirm the cross-service health mesh check actually connects — real Docker, real network, real response.

---

# CC4 — Asset Pipeline + Open World + Multi-Service Merge Live Check

> Confirm assets and multi-service merge work against real generated output, not fixtures.
>
> 1. Take a real multi-unit build output (from CC3's live check or a fresh small multi-service spec) and run it through the real `integrator.py`.
> 2. Confirm the real generated `docker-compose.yml` passes `docker compose config -q` — actually run this command against the actual file on disk.
> 3. Confirm `asset_decomposer.py` produces real asset units from a real IR's entity list — count them, confirm the count matches the entity count in the IR, not an assumed number.
> 4. Call the real `_gen_sprite()` function for one real entity and confirm it either returns a real image byte stream from generation, or — if CC5's router is wired — routes to a real Kenney/OGA fetch and returns a real file path that exists on disk.
> 5. If `open_world_generator.py` is complete, run it against a real open-world IR fragment and confirm real chunk/biome output files are written to disk, not just returned as in-memory objects.

---

# CC5 — Asset Router Live Check

> Confirm the router actually fetches real assets from the real internet, not mocked HTTP.
>
> 1. Call `route_asset("frigate", ["spaceship", "frigate"], "sprite")` for real — real network call to kenney.nl, no mocking.
> 2. Confirm a real file exists on disk at the returned path after the call completes.
> 3. Confirm the license field on the real `AssetResult` is `"CC0"` for the Kenney hit, and confirm `ASSET_CREDITS.md` was actually written to disk with correct content.
> 4. Call `route_asset` for an entity with no Kenney index match (e.g. `"necromancer_boss"`) and confirm it actually falls through to a real OpenGameArt search — real HTTP request, real HTML parse, not a stub response.
> 5. Confirm the SQLite cache at `assets/.cache/asset_cache.db` actually contains a row for the entity fetched in step 1 — query the real database file, don't assume the write succeeded.
> 6. Confirm `register_asset_router` was actually called at import time — check that `core.game_asset_pipeline._asset_router` is not `None` after importing `conductor.asset_fetcher`.

---

# CC0-V2 — State Machine + Evidence Core Live Check

> Confirm the guard is actually enforced across the real, running codebase — not just in isolated tests.
>
> 1. Run the grep audit for real, right now, against the current state of the entire codebase: `grep -rn "\.state\s*=" --include="*.py" .` and `grep -rn "\.status\s*=" --include="*.py" .`. Report every hit found. For each, confirm it goes through `transition()` or is a legitimate non-unit assignment — do not assume the earlier audit is still accurate, code may have changed since.
> 2. Attempt a real illegal transition against a real unit object from a real in-progress or completed build. Confirm it actually raises.
> 3. Attempt to transition a real unit to `APPROVED` with no `VerificationRecord` — confirm it actually raises against real code, not a test double.
> 4. Find one real unit that has actually reached `APPROVED` state in the live system (query the real DB). Confirm it has a real `VerificationRecord` attached with real level results — not null, not empty.
> 5. Confirm the cache hit rule works for real: take a real unit's `input_hash`, verify a record exists on disk at `data/verification/{unit_id}/{input_hash}.json`, then re-request verification for the same hash and confirm no new checks run (timestamp on the returned record matches the cached one).

---

# CC1-V2 — L1 Mechanical Verification Live Check

> Confirm each syntax tool actually runs against real generated files, not synthetic snippets.
>
> 1. Take a real Python file from a real completed unit build and run the actual `verify_l1` check against it. Confirm `py_compile` genuinely executes as a subprocess (not mocked) and returns a real exit code.
> 2. If any Godot units have been built, run the real `godot --headless --check-only` command against a real `.gd` file and confirm it executes (or report BLOCKED if Godot binary isn't available in this environment).
> 3. Introduce one real syntax error into a copy of a real generated file, run `verify_l1` against it, and confirm it actually fails with the real compiler message captured verbatim in the `CheckResult`.
> 4. Run the asset reference check against a real generated file that references a real asset ID, using the real manifest from CC4/CC5's live output. Confirm it resolves correctly against real data, not a hand-built manifest.
> 5. Run the secret scan against real generated code and confirm it does not false-positive on legitimate code (e.g. a variable named `api_key_field` that isn't actually a secret) — this is a real risk with regex-based scanners, check it for real.

---

# CC2-V2 — Test Planner + L2 Sandbox Live Check

> Confirm tests are generated at real decompose time and the builder genuinely never sees them.
>
> 1. Run the real `GameDecomposer.decompose()` against a real spec and confirm each returned real unit has a real test file already written to disk before any build call happens — check file timestamps, decompose time must be earlier than build time.
> 2. Pull the actual prompt string sent to the real builder LLM for one real unit and grep it for the test file's content. Confirm zero matches — this must be checked against the real prompt as actually sent, not the prompt template.
> 3. Run the real sandboxed test execution against a real unit's real generated code and confirm it actually executes inside a container/sandbox with no network — attempt a real network call from inside a test and confirm it's genuinely blocked, not just theoretically blocked.
> 4. Run the real determinism check against a real generated damage/loot function. If the real function uses unseeded randomness, confirm the check genuinely catches it with two real executions producing different real output.
> 5. If GDScript units exist, run the real GUT test runner headless against real generated GDScript and confirm real pass/fail output, not a mocked result.

---

# CC3-V2 — L3 Integration Verification Live Check

> Confirm boot tests and cross-service probes work against a real merged build, real Docker, real containers.
>
> 1. Take a real merged multi-service output (from a real Integrator run) and actually run `docker compose up` against it. Wait for real healthchecks, not a simulated wait.
> 2. If any service fails to boot, confirm the real error and real container logs are captured in the `CheckResult` — pull actual `docker compose logs` output.
> 3. Run the real cross-service probe: confirm it imports and calls the actual generated client class from the actual generated code, and that a real HTTP request crosses the real Docker network between two real containers.
> 4. Run the real golden-path script against a real single-player build — real spawn, real input injection, real save file written and read back from real disk.
> 5. Measure real memory usage and real frame time during a real 300-frame headless run (Godot or Phaser, whichever is available) and confirm the resource budget check reports real numbers, not placeholders.

---

# CC4-V2 — L4 Semantic Verification Live Check

> Confirm the judge cage works against real code and makes real LLM calls, with real quorum behavior.
>
> 1. Take real generated code from a real unit and run the real comment-stripping pass. Confirm real comments are actually absent from what gets sent to the judge — capture the real payload sent to the LLM API and inspect it.
> 2. Make 3 real judge calls (not mocked) against the same real unit and confirm the real quorum logic correctly computes a majority verdict from real, potentially varying LLM responses.
> 3. Confirm the real judge model configured is actually different from the real builder model used for that unit — check the actual model identifiers in the actual API calls made, not the config file (config could be stale).
> 4. Run L4 twice against the exact same real unit (same input hash) and confirm the second run hits the real cache — check for the absence of new LLM API calls on the second run via request logging.
> 5. Force a real 2-1 quorum split (or find one naturally occurring) and confirm the real system escalates to human review rather than auto-approving — check the actual `VerificationRecord` and Gate state.

---

# CC5-V2 — Wiring, Failure Routing, End-to-End Live Check

> Confirm the entire real pipeline works end to end, right now, on this machine.
>
> 1. Submit one real, complete game spec (something genuinely new, not previously built) through the real `/game/conductor/v2/start` endpoint and let it run to completion or 20-minute timeout, whichever first.
> 2. Confirm every unit that reaches `APPROVED` has a real `VerificationRecord` on disk with real level results, not placeholders — check every single one, not a sample.
> 3. Confirm the real failure routing works: if any unit fails L1 during this real run, confirm exactly 3 real patch attempts occur before escalation — count the actual LLM calls made.
> 4. Confirm `data/verification/` after this real run is genuinely greppable — run `grep -r "FAIL" data/verification/` for real and confirm it returns accurate, real results matching what actually happened during the run.
> 5. If this real run reaches a fully built, fully verified game — actually download the resulting ZIP, extract it, and confirm the files inside are non-empty and match what the `VerificationRecord`s claim was built. This is the final proof: does what got approved actually exist and match its evidence.

---

## After all reports are in

Once every instance has written its `data/live_check/{cc_id}_report.md`, run this consolidation check (any single instance or manually):

```bash
grep -r "FAIL\|BLOCKED" data/live_check/*.md
```

Anything returned here is a real, live integration bug — not a hypothetical one, not a mock mismatch. These are the actual bugs standing between the current codebase and a working system. Fix these before the Celaris re-run and before shipping.

A clean `grep` with zero results across all reports is the actual, evidence-based signal that the system works — not "all unit tests passed," which only proves each piece works in isolation.
