# Prosper Conductor — Phase 4 (L4 scores play) + Quality Repair Loop (#7)

## What changed (all pipeline, no product code)

### Phase 4 — L4 judges a real play transcript (doc §6.4)
- Reordered `_run_post_merge_verification` so the **headless-browser play gate runs BEFORE L3/L4**, not after. The play verdict dict now carries a `transcript` field (trimmed headless run stdout, ≤4000 chars).
- `l4_closure` reads a `_play_transcript` closure cell at call-time and passes it to `verify_l4_adapter` → `build_judge_prompt`, which injects a `PLAY TRANSCRIPT (real headless-browser evidence — L-A liveness / L-B agency / L-C progress)` block into the L4 judge prompt. L4 now judges live play evidence, not just static source.
- Signature threading verified end-to-end: `service.l4_closure` → `verification_wiring.verify_l4_adapter(unit, transcript=...)` → `l4_semantic.build_judge_prompt(..., transcript=...)`.

### #7 — Quality repair loop (the real quality lever)
1. **`_persist_regen_evidence(pid, evidence)`** (service.py): on ANY post-merge hard-fail — entrypoint-synthesis failure, browser play gate fail (`no-boot`/`frozen`/`not-playable`/`scene-mismatch`/`harness-error`/`not-run`), or L3/L4 block — the exact verdict, detail, console_errors, exit code, and play transcript are written to `<project>/regen-evidence.json` (latest + last-9 history). Pure advisory; never fails the gate itself.
2. **Builder injects the evidence into regeneration** (builder.py `build`): if `regen-evidence.json` exists, the build prompt gets a `PRIOR GATE FAILURE — MUST FIX` block naming the failing gate, verdict, detail, and the raw play/context evidence (≤2500 chars). Re-queue the offending unit (`replay_unit` → PENDING) and it regenerates WITH the exact fix context instead of blind.
3. **Cheap per-unit static liveness probe** (builder.py): on Phaser/JS game units, before L1, scans emitted files for the historical root causes of browser-dead builds — `class ... extends Phaser.Scene` missing `preload`/`create`/`update`, and `scene.start('x')` targeting no declared scene key. Surfaced in `notes` (`LIVENESS:...`) so it's visible in the audit trail (advisory early-warning; the reparative path is the regen-evidence re-queue).

## Verified
- All edited files compile + import clean: service.py, builder.py, verification_wiring.py, l4_semantic.py, queue.py.
- `play_v` (19977) runs before `run_post_merge_verification` (21998). `_play_transcript` cell read (17844) resolves at L4 call-time → picks up the transcript written at 20501.
- 3 evidence persist call-sites wired; builder embeds (`PRIOR GATE FAILURE`) + liveness probe present.

## Files touched
- `conductor/service.py` — reorder, transcript field, l4_closure threading, `_persist_regen_evidence`, 3 hard-fail write sites.
- `conductor/verification_wiring.py` — `verify_l4_adapter(unit, transcript=None)`.
- `conductor/verifier/l4_semantic.py` — `build_judge_prompt(..., transcript=None)` + PLAY TRANSCRIPT block.
- `conductor/builder.py` — regen-evidence injection into build prompt, static liveness probe.
