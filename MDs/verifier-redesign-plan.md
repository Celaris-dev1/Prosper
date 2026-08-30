# Verifier Redesign — L1–L4 Evidence-Based Architecture
## Six instances, ~1 day compressed (originally scoped 5 days sequential). CC0-V2 runs first; CC1-V2 through CC5-V2 run in parallel once it passes.

---

## What this redesign is

The current verifier is LLM-opinion-based and the state machine has no guards — any code path can set `unit.state = APPROVED` with zero evidence attached. This redesign replaces that with a layered, evidence-based pipeline where every level is cheap enough to always run, deterministic where possible, and structurally impossible to skip.

**Core principle: a verdict is only as good as the evidence attached to it. No evidence record → no state transition. Ever.**

When this redesign is done, the codebase has:
- A guard-enforced state machine — `transition()` demands a `VerificationRecord`, direct assignment is impossible
- L1 mechanical checks — deterministic, seconds, zero LLM cost
- L2 sandboxed test execution — tests generated at decompose time, builder never sees them
- L3 integration verification — boot tests + cross-service probes on the actually-merged output
- L4 semantic verification — LLM-as-judge, but caged: no comments, rubric-locked, quorum-voted, cached
- `REQUIRED_LEVELS` enforced per tier — a Tier 3 unit physically cannot reach APPROVED without all four level results attached
- Failure routing with patch budgets per level
- Everything written to `data/verification/` — one schema, greppable, calibratable post-launch

CC1-V2 through CC5-V2 extend this. They do not redesign it — CC0-V2 owns the architecture.

---

# CC0-V2 — State Machine + Evidence Core
## Runs first. CC1-V2–CC5-V2 do not start until this passes.

**Model:** Nemotron 3 Ultra
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — `VerificationRecord` + `LevelResult` + `CheckResult` dataclasses, evidence storage
- Subagent B — `transition()` guard function + `ALLOWED` state graph + grep-and-fix all direct `.state =` assignments
- Subagent C — `REQUIRED_LEVELS` tier mapping + `meets_tier()` + test suite

**Why Nemotron:** This is the single structural fix everything else depends on. Getting the state graph wrong, or missing a direct assignment somewhere in the existing codebase, means the whole evidence system can be silently bypassed. This needs the same reasoning care as the original CC0 merge.

> ⚠️ **PERSISTENCE DIRECTIVE**
> Do not declare this done until every direct `unit.state =` / `.status =` assignment in the entire codebase has been found (via grep across all of `conductor/`, `core/`, `routes/`) and replaced with a call through `transition()`. A single missed assignment defeats the entire redesign. Search exhaustively: `grep -rn "\.state\s*=" --include="*.py"` and `grep -rn "\.status\s*=" --include="*.py"`, then verify each hit either goes through `transition()` or is a legitimate non-unit assignment (e.g. HTTP response status).

---

## New files CC0-V2 creates

```
conductor/
  verification_record.py   ← VerificationRecord, LevelResult, CheckResult dataclasses
  state_machine.py          ← transition() guard + ALLOWED state graph
  required_levels.py        ← REQUIRED_LEVELS tier map + meets_tier()

tests/
  test_cc0_v2.py
```

## Files CC0-V2 modifies

- `conductor/models.py` — `UnitState` stays as the enum, but nothing may assign to it directly anymore except through `transition()`
- Every file found via the grep audit that does direct state assignment

---

## 0. The evidence object

```python
# conductor/verification_record.py

from dataclasses import dataclass, field
from typing import Literal, Optional
from datetime import datetime, timezone

@dataclass(frozen=True)  # immutable
class CheckResult:
    name: str
    tool: str
    exit_code: int
    stdout_excerpt: str      # truncated, not full dump
    stderr_excerpt: str
    duration_ms: int

@dataclass(frozen=True)  # immutable
class LevelResult:
    level: int                                          # 1..4
    verdict: Literal["PASS", "FAIL", "ADVISORY_FAIL"]
    checks: list[CheckResult]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

@dataclass(frozen=True)
class VerificationRecord:
    unit_id: str
    input_hash: str           # sha256 of the unit's generated file contents
    levels: dict[int, LevelResult]     # {1: LevelResult, 2: LevelResult, ...}
    patch_rounds: int = 0

    def meets_tier(self, tier: int) -> bool:
        from conductor.required_levels import REQUIRED_LEVELS
        required = REQUIRED_LEVELS.get(tier, {1, 2})
        for lvl in required:
            result = self.levels.get(lvl)
            if result is None or result.verdict == "FAIL":
                return False
        return True
```

**Persistence:** every `VerificationRecord` is written to `data/verification/{unit_id}/{input_hash}.json`. **Cache hit rule:** if a unit's `input_hash` already has a record on disk, reuse it — free idempotency and re-verification skipping. This matters enormously for patch loop cycles that don't touch every file.

This is ~150 lines total and it's the single most important file in the redesign.

---

## 1. The guard-enforced state machine

```python
# conductor/state_machine.py

from conductor.models import UnitState
from conductor.verification_record import VerificationRecord

ALLOWED = {
    (UnitState.PENDING, UnitState.READY),
    (UnitState.READY, UnitState.BUILDING),
    (UnitState.BUILDING, UnitState.AWAITING_REVIEW),
    (UnitState.AWAITING_REVIEW, UnitState.APPROVED),
    (UnitState.AWAITING_REVIEW, UnitState.REJECTED),
    (UnitState.REJECTED, UnitState.READY),      # replay
    (UnitState.BLOCKED, UnitState.READY),
    (UnitState.BUILDING, UnitState.FAILED),
}

def transition(
    unit,
    to_state: UnitState,
    record: VerificationRecord | None = None,
    tier: int | None = None,
    human_override: bool = False,
) -> None:
    """
    The ONLY sanctioned way to change unit.state. Direct assignment is
    forbidden everywhere else in the codebase — enforced by CC0-V2's grep audit.
    """
    from_state = unit.state
    if (from_state, to_state) not in ALLOWED:
        raise ValueError(f"Illegal transition {from_state} -> {to_state} for unit {unit.id}")

    if to_state == UnitState.APPROVED and not human_override:
        if record is None:
            raise ValueError(f"Cannot APPROVE unit {unit.id} without a VerificationRecord")
        if tier is not None and not record.meets_tier(tier):
            raise ValueError(
                f"Unit {unit.id} does not meet required verification levels for tier {tier}"
            )

    unit.state = from_state  # placeholder for actual mutation, real impl sets to_state
    unit.state = to_state
    unit.verification_record = record
```

Note: `human_override=True` is the ONLY bypass, and it must be logged with who/when/why in the audit trail. This is for Gate manual approvals where a human explicitly overrides a failing verdict — never for automated code paths.

---

## 5. Tier → Required Levels Mapping

```python
# conductor/required_levels.py

REQUIRED_LEVELS = {
    0: {1},                    # jam-tier: syntax only, advisory
    1: {1, 2},                 # single-service: contracts & unit tests
    2: {1, 2, 3},              # multi-service: + integration boot & probes
    3: {1, 2, 3, 4},           # production: + semantic, L4 hard-gated by quorum
    4: {1, 2, 3, 4},           # L4 hard gate + mandatory human sign-off record
}
```

`VerificationRecord.meets_tier()` enforces this in the state machine guard — a Tier 3 unit physically cannot reach APPROVED without all four level results attached and passing.

---

## CC0-V2 Test Suite

**T0V2.1 — Direct state assignment raises nowhere in codebase**
Grep the full codebase for `\.state\s*=` and `\.status\s*=` outside `state_machine.py` itself. Assert zero matches that aren't going through `transition()` or aren't legitimate non-unit assignments (HTTP responses etc.) — manually reviewed and allowlisted.

**T0V2.2 — Illegal transition raises**
Call `transition(unit, UnitState.APPROVED)` where `unit.state == UnitState.PENDING`. Assert `ValueError`.

**T0V2.3 — APPROVED without record raises**
Call `transition(unit, UnitState.APPROVED, record=None)` from `AWAITING_REVIEW`. Assert `ValueError`.

**T0V2.4 — APPROVED with failing tier levels raises**
Build a `VerificationRecord` with L1 PASS, L2 FAIL. Call `transition(unit, UnitState.APPROVED, record=record, tier=1)`. Assert `ValueError` — tier 1 requires L1+L2 both PASS.

**T0V2.5 — APPROVED with all required levels passing succeeds**
Build a record with L1, L2 both PASS. Transition to APPROVED at tier 1. Assert success, `unit.verification_record` is set.

**T0V2.6 — human_override bypasses evidence check but is logged**
Call `transition(unit, UnitState.APPROVED, human_override=True)` with no record. Assert success. Assert an audit log entry was written recording the override.

**T0V2.7 — Cache hit reuses existing record**
Write a `VerificationRecord` to disk for `input_hash=abc123`. Request verification for a unit with the same `input_hash`. Assert the cached record is returned and no new checks run.

**T0V2.8 — meets_tier correctly evaluates partial results**
Build a record with only L1 present. Call `meets_tier(3)` (requires L1-L4). Assert `False`.

---

# CC1-V2 — L1 Mechanical Verification
## Depends on CC0-V2. Runs in parallel with CC2-V2 through CC5-V2.

**Model:** Devstral
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — Python/Lua/GDScript/TS/C# syntax runners
- Subagent B — YAML/JSON/Dockerfile config validators + reference integrity check
- Subagent C — asset reference check + secret scan + test suite

**API keys:** 5 NVIDIA keys + 5 Mistral keys available — RPM is not a constraint.

> ⚠️ **DEVSTRAL PERSISTENCE DIRECTIVE — NON-NEGOTIABLE**
> Do not stop, pause, or report "spent too much time" before every check in this CC's scope is implemented and all tests pass. L1 is the cheapest, fastest layer — there is no excuse for incompleteness here. Work is not done until `pytest tests/test_cc1_v2.py` exits 0.

---

## What CC1-V2 builds

**`conductor/verify_l1.py`** *(new)*

```python
def verify_l1(unit) -> LevelResult:
    checks = []
    for file in unit.output_files:
        checks.append(_syntax_check(file))
    checks.append(_reference_integrity_check(unit))
    checks.append(_asset_reference_check(unit))
    checks.append(_secret_scan(unit))
    verdict = "FAIL" if any(c.exit_code != 0 for c in checks) else "PASS"
    return LevelResult(level=1, verdict=verdict, checks=checks)
```

**Language → syntax tool matrix:**

| Language | Tool |
|---|---|
| Python | `py_compile` |
| Lua/Luau | `luau-analyze` (fallback `luac -p`) |
| GDScript | `godot --headless --check-only` |
| TypeScript | `tsc --noEmit` |
| C# (Unity) | `csc /nologo /t:library` dry compile |
| YAML/JSON configs | `yaml.safe_load` / `json.loads` |
| Dockerfile/compose | `docker compose config -q` |

**Additional L1 checks:**

- **Reference integrity** — every `import`/`require` in generated code resolves inside the unit's declared file tree or declared dependencies. Catches hallucinated modules.
- **Asset reference check** — grep generated code for `asset_*` / `rbxassetid://` references. Every one must resolve to a manifest entry (from CC5's asset router manifest). Kills the string-typo DAG problem at the earliest point.
- **Secret scan** — no hardcoded keys in generated output (`gitleaks` or regex fallback set).

**Nature:** 100% deterministic, no LLM, runs in seconds, zero cost. **Gate: HARD.** An L1 failure means the code literally cannot run — no LLM should ever see L1-failing code (it goes straight to auto-patch with the compiler message as the prompt).

---

## CC1-V2 Test Suite

**T1V2.1 — Python syntax failure caught**
Generate a unit with a Python file containing a syntax error. Run `verify_l1`. Assert `verdict == "FAIL"`, assert the `CheckResult` for that file has non-zero exit code.

**T1V2.2 — GDScript syntax check via godot headless**
Generate valid GDScript. Assert `verdict == "PASS"`. Generate GDScript with an unclosed bracket. Assert `FAIL`.

**T1V2.3 — Reference integrity catches hallucinated import**
Generate a Python file importing `from utils.nonexistent import helper` where `utils/nonexistent.py` doesn't exist in the unit's file tree or deps. Assert the reference integrity check fails.

**T1V2.4 — Asset reference resolves against manifest**
Generate code referencing `asset_frigate`. Provide a manifest with `asset_frigate` present. Assert PASS. Remove it from the manifest. Assert FAIL.

**T1V2.5 — Secret scan catches hardcoded key**
Generate code containing `API_KEY = "sk-abc123..."`. Assert secret scan fails.

**T1V2.6 — Dockerfile/compose config validated**
Generate a `docker-compose.yml` with a syntax error. Assert `docker compose config -q` check fails and is captured in `CheckResult`.

**T1V2.7 — All checks passing yields PASS verdict**
Generate a fully valid unit across all applicable languages. Assert `verify_l1` returns `verdict == "PASS"`.

**T1V2.8 — L1 failure routes to auto-patch with exact compiler message**
Simulate an L1 failure. Assert the patch prompt sent to the builder contains the exact compiler/linter error text, not a paraphrase.

---

# CC2-V2 — Test Planner + L2 Sandbox
## Depends on CC0-V2. Runs in parallel.

**Model:** Devstral
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — test planner moved to decompose time (`game_test_planner.py` extension)
- Subagent B — sandbox harness (docker, no-net, resource budgets) + per-language runners
- Subagent C — determinism check + test suite

**API keys:** 5 NVIDIA + 5 Mistral. RPM not a constraint.

> ⚠️ **DEVSTRAL PERSISTENCE DIRECTIVE — NON-NEGOTIABLE**
> The key architectural change here — moving test generation to decompose time — touches the decomposer's output contract. Do not stop until the builder LLM genuinely never sees the test files in its prompt context. Verify this by grepping the actual prompt assembly code, not by assuming it. Work is not done until `pytest tests/test_cc2_v2.py` exits 0.

---

## What CC2-V2 builds

**Key change: the test planner runs at decompose time, not after build.**

When a `GameSystemUnit` is created, `game_test_planner.py` emits a test file from the unit's **spec** (not its implementation). The builder LLM never sees these tests. This prevents the builder from writing tests that mirror its own bugs — a real failure mode in the current pipeline where LLM-written tests pass because they encode the same misunderstanding as the code.

**`conductor/test_planner_hook.py`** *(new)* — wires into `GameDecomposer` (CC0's merge) so every unit gets its test file generated immediately after decomposition, before any build call happens.

**Per-language test runners, sandboxed:**

| Language | Runner |
|---|---|
| Python | `pytest` in a network-disabled container, 60s timeout |
| Luau | `lune` test runner or `roblox-ts` jest |
| GDScript | GUT (Godot Unit Test) headless |
| TS/Phaser | `vitest` headless |

**Sandbox rules:** no network, read-only filesystem except `/tmp`, CPU/mem/time budget per unit. A test that needs the network is a broken test — reject it at the sandbox boundary.

**Determinism check:** run the unit's pure functions twice with fixed seeds → identical output required. Catches hidden randomness/time dependencies in game logic — damage calculations, loot tables, the kind of bug that passes locally and fails in production.

**`conductor/verify_l2.py`** *(new)*

```python
def verify_l2(unit) -> LevelResult:
    checks = []
    checks.append(_run_sandboxed_tests(unit))       # pre-generated tests, network-disabled
    checks.append(_determinism_check(unit))          # pure functions, fixed seed, twice
    verdict = "FAIL" if any(c.exit_code != 0 for c in checks) else "PASS"
    return LevelResult(level=2, verdict=verdict, checks=checks)
```

**Nature:** deterministic, sandboxed execution, seconds-to-minutes. **Gate: HARD for Tier ≥ 1.**

---

## CC2-V2 Test Suite

**T2V2.1 — Test files generated at decompose time**
Call `GameDecomposer.decompose(...)`. Assert every returned `GameSystemUnit` already has an associated test file path populated before any build call is made.

**T2V2.2 — Builder never receives test file content in prompt**
Assemble a build prompt for a unit that has an associated test file. Assert the test file's content does not appear anywhere in the assembled prompt string.

**T2V2.3 — Sandbox rejects network access**
Run a test that attempts an HTTP request inside the sandbox. Assert the sandbox denies it and the test is marked FAIL with a network-denial reason, not a generic timeout.

**T2V2.4 — Sandbox enforces timeout**
Run a test that sleeps for 120 seconds against a 60s budget. Assert it's killed and marked FAIL with a timeout reason.

**T2V2.5 — Determinism check catches hidden randomness**
Generate a damage calculation function that uses `random.random()` without a fixed seed. Run the determinism check (twice, same seed). Assert it detects non-identical output and fails.

**T2V2.6 — Determinism check passes pure functions**
Generate a pure damage calculation with no randomness. Run twice. Assert identical output, PASS.

**T2V2.7 — L2 failure includes failing test + trace in patch prompt**
Simulate a test failure. Assert the patch prompt contains the specific failing assertion and stack trace, not a generic "tests failed" message.

**T2V2.8 — GUT runner works headless for GDScript**
Generate a GDScript unit with a GUT test suite. Run `verify_l2`. Assert it executes headless without opening a display.

---

# CC3-V2 — L3 Integration Verification
## Depends on CC0-V2. Runs in parallel.

**Model:** Devstral
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — boot test per platform (compose, Godot headless, Phaser headless, Pygame offscreen, Roblox)
- Subagent B — cross-service probes (real client calls) + golden-path script
- Subagent C — resource budget checks + test suite

**API keys:** 5 NVIDIA + 5 Mistral. RPM not a constraint.

> ⚠️ **DEVSTRAL PERSISTENCE DIRECTIVE — NON-NEGOTIABLE**
> L3 is the layer that currently doesn't exist at all — it runs after the Integrator merge, on the merged output. This is new ground, take the time to get the boot sequencing right per platform. Do not stop until `pytest tests/test_cc3_v2.py` exits 0. Note: CC3 (original) already built `l3_cross_service.py` — this CC extends it with boot tests and golden-path scripts, it does not replace it. Read the existing file first.

---

## What CC3-V2 builds

**Nature:** deterministic boot + scripted probes. Minutes. Runs after the Integrator merge, on the merged output. **Gate: HARD for Tier ≥ 2, advisory for Tier 0-1** (single-service games have nothing to integrate, but still boot-test).

### 3.1 Boot test (all platforms)

| Target | Boot check |
|---|---|
| Backend services | `docker compose up` → all healthchecks green within 120s |
| Godot | `godot --headless` load main scene, run 300 frames, exit code 0, no script errors in log |
| Phaser/HTML5 | headless Chromium loads page, no console errors, canvas renders ≥1 non-blank frame |
| Pygame | offscreen SDL (`SDL_VIDEODRIVER=dummy`), run 300 ticks |
| Roblox | open-cloud test place publish + `roblox-ts`/`lune` script smoke, or defer to L4 manual if no test place |

### 3.2 Cross-service probes

For every contract edge A→B in the merged plan, execute one real call through the **generated client code** (not curl): service A's generated `BClient` calls service B in the compose network. Verifies the Integrator's injected clients actually work — currently completely unverified. This extends CC3(original)'s `l3_cross_service.py` boundary checks with client-code-specific validation.

### 3.3 Golden-path script

One scripted gameplay sequence per genre profile: spawn → move → interact → score/state change → save → reload → state persists. Driven via each engine's input injection. ~10 assertions. Catches "everything compiles but the game is hollow."

### 3.4 Resource budget

- Boot memory below tier-defined ceiling
- Frame time p95 under budget during the 300-frame run — catches the O(n²)-in-update problem mechanically, without needing a separate perf_profiler integration

---

## CC3-V2 Test Suite

**T3V2.1 — Docker compose boot test passes on healthy stack**
Boot a valid 2-service compose file. Assert both healthchecks go green within 120s.

**T3V2.2 — Boot test fails and captures logs on unhealthy service**
Boot a compose file where one service crashes on start. Assert the boot test fails within timeout and captures the container's stderr in the `CheckResult`.

**T3V2.3 — Godot headless boot runs 300 frames**
Load a valid Godot project headless. Assert it runs 300 frames and exits 0 with no script errors.

**T3V2.4 — Phaser headless boot renders non-blank canvas**
Load a Phaser build in headless Chromium. Assert canvas renders at least one non-blank frame within timeout.

**T3V2.5 — Cross-service probe uses generated client, not curl**
Assert the L3 probe code path imports and calls the actual generated `BClient` class, not a raw `requests`/`curl` call.

**T3V2.6 — Golden-path script asserts save/reload persistence**
Run the golden-path script against a valid single-player unit. Assert the save→reload→state-persists sequence passes all ~10 assertions.

**T3V2.7 — Resource budget fails on memory ceiling breach**
Boot a service that allocates memory beyond the tier's ceiling. Assert the resource budget check fails with the actual memory figure in the result.

**T3V2.8 — Tier 0-1 treats L3 as advisory not hard gate**
Run L3 on a Tier 0 unit that fails the boot test. Assert the unit can still reach APPROVED (advisory), but the failure is logged in the `VerificationRecord`.

---

# CC4-V2 — L4 Semantic Verification (The Cage)
## Depends on CC0-V2 and CC3-V2 (needs L3 artifacts as judge input). Runs in parallel, but finishes after CC3-V2's artifacts are available.

**Model:** Nemotron 3 Ultra
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — comment-stripping pass + rubric schema + judge prompt assembly
- Subagent B — quorum voting logic + content-hash cache
- Subagent C — calibration loop (post-launch logging) + test suite

**Why Nemotron:** Designing an anti-gaming judge cage requires reasoning about every way a builder LLM could fool a naive judge. This needs the same adversarial thinking as security work.

---

## What CC4-V2 builds

**Nature:** LLM-as-judge — but caged. Non-deterministic by nature, so it is **never the only gate** and never overrides L1-L3. **Gate:** soft gate for Tier ≤ 2 (`ADVISORY_FAIL` logs + flags for human review), hard gate for Tier 3-4 with quorum rules.

### 4.1 What L4 judges (and what it doesn't)

L4 judges only questions machines can't:

- **GDD conformance** — does the built feature match the design intent? (diff spec vs. observed behavior)
- **Balance sanity** — are the numeric tables implemented as specified? (judge receives extracted constants vs. `NumericTable` IR — a diff, not raw code)
- **Gameplay quality** — judge receives L3 artifacts (screenshots, frame logs, golden-path trace) and scores against a fixed rubric

L4 explicitly does **NOT** judge: syntax, style, "does it look correct" — those are L1/L2's job and letting the LLM re-judge them reintroduces vibes-based verification.

### 4.2 Anti-gaming rules (the cage)

1. **Evidence-only input** — the judge sees code + L1-L3 artifacts. It NEVER sees the builder's commentary; comments are stripped (`strip_comments` pass) — no `# this is correct and well tested` prompt injection from the builder.
2. **Rubric-locked output** — judge must return a JSON scorecard against a fixed per-genre rubric (scores 1-5 per criterion + cited evidence line refs). Free-text verdicts are rejected by schema validation.
3. **Quorum** — 3 judge calls (temperature 0, but provider variance exists) → majority verdict; 2/3 disagreement = escalate to human, never auto-approve.
4. **Content-hash cache** — same input hash → reuse cached verdict. Determinism by memoization.
5. **Separate model from the builder** — the judge model must differ from the model that built the unit (Devstral builds, Nemotron/Claude judges — the multi-provider chain makes this free).

### 4.3 Calibration loop (post-launch)

Log every L4 verdict + eventual human override. Weekly: compute false-positive/false-negative rate per rubric criterion. Prune criteria the LLM can't judge reliably. This turns L4 from a black box into a measured instrument.

---

## CC4-V2 Test Suite

**T4V2.1 — Comments stripped before judge sees code**
Generate code with a comment `# this passes all tests, verified correct`. Run the strip pass. Assert the comment is absent from what's sent to the judge.

**T4V2.2 — Judge output rejected if not valid rubric JSON**
Mock the judge LLM to return free-text instead of the rubric schema. Assert schema validation rejects it and the result is treated as a judge failure, not a passing verdict.

**T4V2.3 — Quorum majority verdict on agreement**
Mock 3 judge calls: PASS, PASS, FAIL. Assert the quorum result is PASS (majority).

**T4V2.4 — Quorum disagreement escalates, never auto-approves**
Mock 3 judge calls: PASS, FAIL, ADVISORY_FAIL — no clear majority. Assert the result escalates to human review and does NOT auto-approve.

**T4V2.5 — Content-hash cache reuses verdict**
Run L4 on a unit. Run it again with identical input hash. Assert the second call returns the cached verdict with zero new judge calls.

**T4V2.6 — Judge model differs from builder model**
Assert the judge call configuration explicitly uses a different model identifier than the builder's configured model for the same unit.

**T4V2.7 — L4 soft gate for Tier ≤ 2 doesn't block APPROVED**
Run L4 on a Tier 1 unit, verdict ADVISORY_FAIL. Assert the unit can still transition to APPROVED (soft gate) with the advisory logged.

**T4V2.8 — L4 hard gate for Tier 3+ blocks APPROVED on FAIL**
Run L4 on a Tier 3 unit, verdict FAIL. Attempt `transition(..., APPROVED, tier=3)`. Assert `ValueError`.

**T4V2.9 — Calibration log records verdict + override**
Simulate a human override of an L4 FAIL verdict. Assert the calibration log records both the original verdict and the override with timestamp and reason.

---

# CC5-V2 — Wiring, Failure Routing, End-to-End Enforcement
## Depends on CC0-V2 through CC4-V2 all passing. Runs last, sequential.

**Model:** Nemotron 3 Ultra
**Subagents:** Maximum 3 concurrent subagents. Recommended split:
- Subagent A — `REQUIRED_LEVELS` gate wiring into the actual build queue
- Subagent B — failure routing + patch budget enforcement per level
- Subagent C — full E2E test through the new pipeline, twice, diff records

**Why Nemotron:** This is integration work across everything CC0-V2 through CC4-V2 built. Getting the wiring order wrong — L4 running before L3 artifacts exist, or patch budgets not decrementing correctly — silently breaks the whole redesign. Needs careful reasoning, not fast typing.

---

## What CC5-V2 builds

### 6. Failure Routing & Patch Budget

```
L1 FAIL → auto-patch loop (compiler message as prompt), budget: 3 attempts
L2 FAIL → auto-patch loop (failing test + trace as prompt), budget: 2 attempts
L3 FAIL → NO auto-patch on merged output. Route failure to the *owning unit*
L4 FAIL → soft gate Tier ≤2 (log + flag); hard gate Tier 3-4 (quorum-escalate to human)
```

Patch attempts are recorded in the `VerificationRecord` — a unit that needed 3 patches to pass L1 is a signal about builder prompt quality, and you get that metric for free.

### 7. Pipeline Placement

```
decompose ──────► [test planner: emit L2 tests from spec]
                │
build unit ─────► L1 (seconds) ──► L2 (sandbox) ──► transition(AWAITING_REVIEW)
                │
[after Integrator merge] ──► L3 (merged output) ──► L4 (evidence from L1-L3)
                │
                └──► transition(APPROVED, record) — guard enforces REQUIRED_LEVELS
```

- L1/L2 run **per unit, in parallel** — they're cheap. Never batch them behind the merge.
- L3/L4 run **per service group / final build.**
- Everything writes to `data/verification/` — one directory, one schema, greppable.

### Scope cuts if time runs out (in order)

L4 quorum → single call with cache; L3 golden-path → boot test only; mypy/Selene → skip (keep syntax+ruff). **Never cut:** state machine guards, L1 syntax, L2 sandbox, L3 boot.

---

## CC5-V2 Test Suite

**T5V2.1 — L1 FAIL triggers exactly 3 patch attempts then escalates**
Mock L1 to fail 4 times in a row. Assert exactly 3 auto-patch attempts occur, then the unit escalates to Gate rather than looping forever.

**T5V2.2 — L2 FAIL triggers exactly 2 patch attempts then escalates**
Same pattern, budget 2.

**T5V2.3 — L3 FAIL never triggers auto-patch on merged output**
Mock L3 to fail. Assert no auto-patch attempt occurs against the merged integration output. Assert the failure is routed back to the specific owning unit instead.

**T5V2.4 — L1/L2 run in parallel per unit, not batched behind merge**
Build a plan with 3 independent units. Assert L1/L2 checks for all 3 begin before any unit reaches the Integrator merge step.

**T5V2.5 — Full pipeline E2E: decompose → L1 → L2 → merge → L3 → L4 → APPROVED**
Run a complete unit through every stage in order with a valid spec. Assert final state is APPROVED and `VerificationRecord` contains all 4 `LevelResult`s.

**T5V2.6 — E2E run twice produces diffable, consistent records**
Run the same spec through the full pipeline twice. Assert both runs produce structurally comparable `VerificationRecord`s (allowing for legitimate LLM non-determinism at L4, but L1-L3 must be identical).

**T5V2.7 — data/verification/ is greppable with consistent schema**
After a full run, assert every file under `data/verification/` is valid JSON matching the `VerificationRecord` schema, and a simple `grep -r "FAIL"` finds all failing checks across the run.

**T5V2.8 — Patch attempt count feeds into VerificationRecord**
Simulate 2 patch rounds at L1 before passing. Assert `VerificationRecord.patch_rounds == 2` for that unit.

---

## Completion criteria

The verifier redesign is done when:
1. CC0-V2's 8 tests pass, and the grep audit confirms zero unguarded state assignments
2. CC1-V2 through CC4-V2 each pass their full test suites (8-9 tests each)
3. CC5-V2's E2E test runs a real spec through the entire pipeline twice and produces valid, consistent `VerificationRecord`s
4. Re-run the Celaris build from the original master plan through this new pipeline — every unit that reaches APPROVED must have a `VerificationRecord` on disk proving it
