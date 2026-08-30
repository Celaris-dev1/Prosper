# 2026-08-10 — MMO Pipeline Session Report

**Session type:** live pipeline testing (GameDecomposer + builder) across differently-sized games
**Scope:** conductor run v1→v10, platform Godot
**Session usage:** 120.6M tokens · $4.25

---

## Goal

Test the redesigned **GameDecomposer + builder** — driven by a **game-scale classifier (tiers 0–4)** that sets unit counts, file counts, token budgets, and required systems — by submitting builds of *different sized games* through the API, one at a time, and reporting "what it built and whether it works" per build. Platforms limited to **Roblox, Phaser, Godot** (no Unity).

## What was tested

The classify → decompose → build → L1 → L2 → gate → approve pipeline, end-to-end, on varied game scales. The redesign's core claim: one classifier should drive correct sizes and produce a *complete, runnable* project, not just a pile of units.

---

## Results

### 🟢 First real build — SUCCESS
**project `5ef524cd` — `space_mmo` (Godot)**

- **13/13 units approved (100%)** — the first real, fully self-produced game build.
- Every unit's files compile clean; JSON schemas parse as single valid documents; imports resolve.

### 🟡 Second build — BLOCKED at 50% (by design)
**project `01a5bd1c` — `mmo_v10` (Godot, fantasy, 18 units)**

- 9 approved / **2 awaiting review** / 7 pending.
- The two parked units — **Auth Server** (`auth_server`) and **Combat** (`combat`) — sit at the root of the dependency graph, so every downstream unit stayed pending and nothing further built.

---

## Key finding: the security-quarantine false positive

Both parked units were **quarantined** — a *hard* park that bypasses the gate's soft auto-approve.

| unit | event |
|---|---|
| auth_server | SECURITY_FAILS:no_hardcoded_secrets · L1_FAIL:reference_integrity · L2_PASS |
| combat | SECURITY_FAILS:no_hardcoded_secrets · L1_PASS · L2_PASS |

**Root cause:** the flag comes from the **model's own `security_checklist` self-report**, not a source scan. `builder.py:921` builds `failed_checks` from the LLM's `no_hardcoded_secrets: false`; `queue.py:262-274` hard-classifies that flag and quarantines. The "secrets" are dev placeholders:

```python
# auth_server/config.py:4
SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev-secret-change-me')
# combat_service.py:18
expected_key = os.getenv("COMBAT_API_KEY", "dev-key")
```

Notably, the gold build (`5ef524cd`) shipped the identical `os.getenv("SECRET_KEY","change-me-in-prod")` pattern the **same day with zero security flags** — the self-flagging heuristic is inconsistent.

## Problems hit & fixed this session

- **Trailing `=== END FILE ===` / `=== END OF RESPONSE ===` leak into the last file body** — the root cause of cross-build py compile errors and JSON "Extra data". Fixed in `builder.py` `_extract_file_blocks` by stripping `=== END FILE ===` *and* everything after it (`re.sub(r"...=== END FILE ===[\s\S]*$", "", raw_body, count=1)`).
- **Fence-unwrap** handling for trailing-space code fences.
- **Count-based chunking** never fired for services because `estimated_files=0`; fixed via `_backfill_output_files` backfill + bookend `estimated_files=6`.
- **No observability on final build failure** — added per-attempt raw capture to `_failed/attempt_{n}_raw.txt` and a full `_failed` dump, plus named-file retry diagnostics.
- **Stale monitors** echoing the shared server log across runs — cleaned up with `TaskStop`.

## Verification gate behavior (confirmed this session)

- Gate non-interactive path: soft parks auto-approve; hard parks (L1 FAIL / L2 real test FAIL / security quarantine) hold in AWAITING_REVIEW.
- The v10 stop was a *hard quarantine by design* — it blocked loudly rather than letting a flagged unit continue.

---

## Status & next step

mmo_v10 is parked at 9/18, waiting on an operator decision for `auth_server` and `combat` (approve the dev-placeholder cleanup, or rebuild without the falsy self-flag). Once they're green, the remaining 7 pending units build automatically and `integration_pass` completes the project — a potentially clean finish to the first real self-contained MMO.

**Deliverable files:**
- Session memory: `memory/prosper-day-2026-08-10.md`
- Day report (full chapter form): `report_prosper_day.{html,md}` → mirrored to `/Docs`
- Reference doc (reusable): → `/Docs`
