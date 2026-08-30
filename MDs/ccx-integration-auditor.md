# CCX — Integration Auditor
## Read AND write access. Runs after CC0-V2 through CC5-V2 all report done, before the live functionality check begins.

---

## Why this instance exists

CC0-V2 through CC5-V2 each independently integrated their own piece into `builder.py`, `queue.py`, and `integrator.py`. Each one made locally reasonable decisions — fallback behavior, call ordering, error handling — without visibility into what the other five were simultaneously wiring into the same files. This is a known, observed risk: CC5-V2's own summary shows it built a fallback ("if CC5-V2 verification wiring fails, fall back to old GameVerifier") entirely on its own judgment, with no way to know whether CC3-V2 or CC4-V2 built compatible or conflicting fallback logic into the same call path.

Each CC's self-report ("Integration Ready", "seamlessly integrates with...") is a claim about what that CC *intended* to wire in, based on the *interface it assumed* the others would expose. It is not proof that the actual, current, merged state of `builder.py` reflects the correct end-to-end order. Self-reports from six instances that each only see their own patch cannot substitute for one read of the actual merged file.

**CCX's only job: read the codebase as it actually exists right now, compare it against the canonical pipeline spec below, and fix whatever doesn't match.** Not rebuild. Not re-architect. Reconcile.

---

## Model

**Nemotron 3 Ultra.** This requires reading six independent sets of changes to the same files and reasoning about whether their combined effect is correct — the same class of judgment the original CC0 merge required, and the same class of judgment CC0-V2 required for the state machine. Devstral is not the right tool for reconciliation work; it's fast at writing new code, not at holding six people's worth of changes in its head simultaneously and finding the seams.

---

## Access

CCX has **read and write access** to the entire codebase, unlike every prior CC which was scoped to its own files. This is deliberate and the only instance in the whole project with this scope, because reconciling cross-cutting integration conflicts requires touching whatever files the conflict actually lives in — it cannot be predicted in advance which file CC3-V2 and CC5-V2 both modified in an incompatible way.

**Constraint despite full access:** CCX does not add new features, does not redesign anything CC0-V2 through CC5-V2 built, and does not second-guess architectural decisions that are internally consistent. CCX's edits are corrective only — making the actual wiring match the spec below, nothing more.

---

## The canonical pipeline — what "correct" means

This is the single source of truth CCX checks the real codebase against. It comes directly from CC5-V2's own design (Part 2 of the verifier redesign document), restated here as the audit target:

```
decompose ──────► [test planner: emit L2 tests from spec]
                │
build unit ─────► L1 (seconds) ──► L2 (sandbox) ──► transition(AWAITING_REVIEW)
                │
[after Integrator merge] ──► L3 (merged output) ──► L4 (evidence from L1-L3)
                │
                └──► transition(APPROVED, record) — guard enforces REQUIRED_LEVELS
```

**Non-negotiable ordering rules, derived from this diagram:**

1. **L2 test files are generated at decompose time**, before any build call — not after. (CC2-V2's responsibility. Verify the actual call site, not the claim.)
2. **L1 always runs before L2** for a given unit, and both run **per-unit, in parallel** across independent units — never batched behind the Integrator merge.
3. **A unit reaches `AWAITING_REVIEW` after L1+L2**, not after L3/L4 — L3/L4 happen later, on the *merged* output, not per-unit.
4. **L3 only runs after the Integrator merge**, on the actual merged output — never on a single unit in isolation, never before merge.
5. **L4 only runs after L3**, and L4's judge receives L1-L3 evidence as its input — if L4 is wired to run without real L3 artifacts available, that is a hard violation.
6. **`transition(APPROVED, record)`** is the only path to APPROVED, and the guard (`state_machine.py`, CC0-V2) must actually be in the call path for every route that can set APPROVED — including any of CC5-V2's fallback branches.
7. **Failure routing must match the table exactly:**
   - L1 FAIL → 3 auto-patch attempts, compiler message as prompt
   - L2 FAIL → 2 auto-patch attempts, failing test + trace as prompt
   - L3 FAIL → **zero** auto-patch attempts on merged output; routes to the owning unit instead
   - L4 FAIL → soft gate (log + flag) for Tier ≤2; hard gate (quorum-escalate to human) for Tier 3+
8. **Every `VerificationRecord` write goes to `data/verification/{unit_id}/{input_hash}.json`** — one schema, one location, regardless of which CC's code path produced it.
9. **The cache hit rule holds globally** — if any code path bypasses the `input_hash` cache check that CC0-V2 built, that's a violation even if the bypassing code path was written by a different CC with good intentions.
10. **Fallback logic, if present anywhere (e.g. CC5-V2's "fall back to old GameVerifier" pattern), must not silently skip the evidence requirement** — a fallback that produces an APPROVED state without a real `VerificationRecord` defeats the entire redesign, regardless of which CC wrote the fallback or why.

---

## Audit procedure

CCX runs these steps in order. Each step reads real files, not summaries.

### Step 1 — Map what actually exists

Open `conductor/builder.py`, `conductor/queue.py`, `conductor/integrator.py`, `conductor/state_machine.py`, `conductor/verification_record.py`, `conductor/required_levels.py`, `conductor/verify_l1.py`, `conductor/verify_l2.py`, `conductor/verify_l3.py`, `conductor/verify_l4.py`, and `conductor/verification_wiring.py` (the file CC5-V2 just created per the screenshot). Read every one in full — not a diff, not a summary, the actual current file content.

For each file, note: what calls what, in what order, and under what conditions. Build a real call graph, not an assumed one.

### Step 2 — Diff the real call graph against the canonical pipeline

Walk through rules 1–10 above one at a time. For each rule, find the actual code that is supposed to enforce it and confirm it does. If a rule's enforcement point cannot be found, that is a violation — report it as such, don't assume it exists elsewhere unseen.

Pay specific attention to:
- **The CC5-V2 fallback pattern from the screenshot.** Trace exactly what "falls back to old GameVerifier" means in the real code. Does that fallback path still go through `transition()` with a real record, or does it bypass the guard? This is the highest-priority single item to check given it's already a confirmed design decision made in isolation.
- **Whether CC3-V2's L3 and CC4-V2's L4 are actually sequenced correctly**, or whether both were wired to trigger off the same event (e.g. both listening for "build complete" rather than L4 specifically listening for "L3 complete").
- **Whether multiple competing patch-loop implementations exist** — e.g. if CC5-V2 wrote a patch budget enforcement and an earlier CC (from the original, pre-redesign master plan) also has patch loop logic still present and active in `builder.py`, confirm only one is actually live, not two running in parallel or in conflict.

### Step 3 — Fix violations

For every violation found in Step 2, make the minimal correction needed to bring the real code in line with the canonical pipeline. Do not rewrite working code that already matches the spec. Do not consolidate for style — only for correctness.

If two CCs' integrations are genuinely incompatible (not just messy — actually contradictory, e.g. two different functions both trying to own the `AWAITING_REVIEW → APPROVED` transition with different evidence requirements), pick the one that matches the canonical pipeline and remove the other, noting which CC's work was removed and why in the audit log.

### Step 4 — Re-run every existing test suite

After any fix, re-run `pytest tests/test_cc0_v2.py tests/test_cc1_v2.py tests/test_cc2_v2.py tests/test_cc3_v2.py tests/test_cc4_v2.py tests/test_cc5_v2.py` together, in one process, not individually. This is itself a meaningful check — tests that all pass individually can still fail when run together if there's shared state contamination between what different CCs built.

### Step 5 — Write the audit report

Write `data/integration_audit/CCX_REPORT.md`:

```markdown
## CCX Integration Audit — {timestamp}

### Rules checked: 10/10

### Violations found: {n}
- [rule #] {description of violation} — {which CC's integration caused it} — {fix applied}

### Fallback logic review
{Specific finding on the CC5-V2 "old GameVerifier" fallback path and whether it respects the evidence guard}

### Combined test suite result
{pass/fail, with output}

### Sign-off
{CLEAN — pipeline matches canonical spec, safe to proceed to live functionality check}
{or}
{NOT CLEAN — remaining issues listed, must be resolved before live functionality check}
```

---

## What CCX explicitly does not do

- Does not add new verification levels or features
- Does not change the canonical pipeline spec itself — if CCX believes the spec is wrong, that's flagged in the report for a human decision, not silently changed
- Does not run the live functionality check itself — that's the next instance's job, and it should only start after CCX signs off CLEAN
- Does not touch anything outside `conductor/` and its direct dependents unless a violation is traced there

---

## Completion criteria

CCX is done when `data/integration_audit/CCX_REPORT.md` exists with a CLEAN sign-off, the combined test suite (all 6 CCs' tests run together in one process) passes, and every one of the 10 canonical pipeline rules has an explicit PASS with the real code location cited as evidence — not "should be fine."

Only after CLEAN does the live functionality check (`live-functionality-check.md`) begin.
