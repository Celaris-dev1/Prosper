# Merger Redesign — stop shipping snake

Scope: `core/game_system_merger.py`, `core/merger.py`, `core/foreman.py`, `core/fault_isolator.py`.
Reference build: `d03fb65f` — 7/7 units APPROVED, merged output = deterministic snake.

---

## 0. TL;DR

Your two root causes are correct and I confirmed both, with exact mechanisms:

- **Default-export synthesis never fires** — not a "path shape it doesn't match". The synthesis
  loop at `:264-283` **only runs on `.ts`/`.tsx` files whose key is in `default_imports`**, and
  `default_imports` keys are built from a path join that is **never normalized**. `game.ts` in
  `core_gameplay/` importing `'../player_controller/PlayerController'` produces the key
  `core_gameplay/../player_controller/PlayerController` — which never equals the real tree key.
  Verified: `posixpath.normpath` is required and absent.
- **`phaser-shim` has no alias** — but the deeper issue is that the shim is a *browser-time*
  artifact injected by `_ensure_phaser_entrypoint`, while `_bundle_ts_tree` runs esbuild with
  `--external:phaser` only. `'phaser-shim'` is bare, unlisted, un-aliased, and not external.

But fixing only those two leaves the actual defect intact. The real problem is architectural:

> **The merger silently substitutes a different game and reports success.** Snake is not a
> fallback — it is a **fabricated deliverable**. Build `d03fb65f` returned `status: success`
> with `merged: None` while all 7 units were APPROVED and the user's game was discarded.

This is the same failure class as the L3/L4 gate: *a check that cannot fail produces a false
pass.* There, a gate reported PASS on a frozen game. Here, a merger reports success on a game
that isn't the user's. Fix the two bundler bugs, and the next unresolved import silently ships
snake again.

---

## 1. Verified findings

### A. The two bundler defects

| # | Where | Finding |
|---|---|---|
| A.1 | `game_system_merger.py:252` | `str(PurePosixPath(base) / _imp)` — **no `normpath`**. Any `../` import yields a key like `core_gameplay/../player_controller/X` that matches nothing in `all_paths`. Confirmed by execution. This is why the log shows no `synthesized default export` line for any file. |
| A.2 | `:258-259` | Candidate list has `"/index"`, `.js`, `.ts` … but `_stem` is built with `.with_suffix("")`, which on a path containing `..` behaves on the last component only — compounding A.1. |
| A.3 | `:264-266` | Synthesis **skips `.js`/`.mjs` entirely** (`if not path.endswith((".ts",".tsx")): continue`). A named-export **JS** module imported as default is never fixed. |
| A.4 | `:270` vs `:280` | `re.search(r"export\s+default")` checked twice, second guarded by `\bexport\s+default\b`. Dead branch, harmless but signals the pass was patched blind. |
| A.5 | `:272-275` | Named-export regex misses `export { Foo }` / `export { Foo as Bar }` re-export form — a common LLM emission. |
| A.6 | `:723-726` | esbuild invoked with `--external:phaser` only. **`phaser-shim` is neither external nor aliased** → "Could not resolve" → esbuild treats bare specifier as a package. Matches error #1 exactly. |
| A.7 | `:685-692` | `pending_aliases` built **only** for dirs where `_d != _d.replace("_","-")`. A tree with no underscore dirs yields `pending_aliases == {}` → `shim_dir` stays `None` → the entire `--alias` block at `:727-738` is skipped. |
| A.8 | `:189-190` | `_fix_imports` returns unchanged unless `platform` is **exactly** `"phaser+js"`. `"phaser"`, `"phaser+ts"`, `"javascript"` silently skip the whole pass. Same normalization bug class as `verify_l3.py:310` in the gate review. |
| A.9 | `:196` | Import-fixing loop skips `.tsx`/`.jsx` (`endswith((".js",".ts",".mjs"))`) while the default-export pass at `:246` includes them. Inconsistent extension sets across passes in the same function. |
| A.10 | `:639` | `_resolve` falls back to `key.endswith("/" + tails[-1])` — matches **any** file with the same basename. Two units both shipping `main.ts` → wrong boot chosen nondeterministically (dict order). |

### B. The fabrication problem (the actual redesign target)

| # | Where | Finding |
|---|---|---|
| B.1 | `:977-999`, `:1103-1300` | On total candidate failure the merger **injects a complete, unrelated snake game** and returns it as the deliverable. |
| B.2 | `:891-898` comments | The generated arcade scene ships `"Hello Snake Eater!"` label-only; the merger's answer is to substitute snake. The generator defect is being masked, not reported. |
| B.3 | `:1038-1101` `_gamplay_is_dead_stub` | Heuristic (`this.(player\|body\|snake\|ball\|paddle\|hero\|ship)`) decides whether a real game is discarded. A valid game using different identifiers is destroyed by a regex. |
| B.4 | `:915-955` | The "BOOTS-BUT-UNPLAYABLE" guard duplicates what the play gate does properly with a live browser — but here it runs on **source text** and its verdict is destructive. |
| B.5 | `:82-103` | Integrity failures write `__INTEGRITY_REPORT__.json` into the tree and are explicitly **"Non-fatal for the build"**. The report ships inside the user's ZIP as an artifact. |
| B.6 | `:97-103` | `except Exception` around the integrity gate → a crash becomes a JSON blob in the deliverable. Same fail-open pattern as `service.py:418`. |
| B.7 | foreman `:336` | `job.merged_project_id = merged.get("project_id")` — matches the `merged: None` symptom on the status endpoint (see C.1 for why). |

### C. Foreman / merger contract breaks

| # | Where | Finding |
|---|---|---|
| C.1 | `foreman.py:328-336` vs `merger.py:320-326` | **Signature mismatch.** Foreman calls `merger.merge(job_id=, project_name=, services=, projects=, shared_env=, contracts=)`. The real signature is `merge(project_id, name, summary, plan, service_files)`. **Every call raises `TypeError`.** It is swallowed at `:337-338` as `"Merger warning (staging already done)"`, so `merged_project_id` stays `None` — exactly the reported symptom. Also: `merger.merge` is **sync**, but is `await`ed. |
| C.2 | `merger.py:320` | Returns a `Project`, not a dict — `merged.get(...)` would fail even if the signature matched. |
| C.3 | `foreman.py:340` | `job.status = "success"` is set **unconditionally** after the swallowed failure. No compose, no `.env.example`, no `contracts.md`, no README — reported as success. |
| C.4 | `foreman.py:319` + `:322` | Two merge systems run over the same job: `fault_isolator.merge_successful_stages` (file copy) then `merger.merge` (compose/env/README). Neither knows about the other; the second is dead code today. |
| C.5 | `fault_isolator.py:70-93` | `merge_successful_stages` copies files from all successful stages into one tree with **no collision detection** — last writer wins, silently. Two services shipping `config.py` → one is lost. |
| C.6 | `fault_isolator.py:84-89` | No path containment check on `rel`. A crafted/buggy relative path escapes `target_dir` via `shutil.copy2`. |
| C.7 | `fault_isolator.py:34-39` | `__exit__` writes `"success"` whenever no exception propagated. `foreman.py:416-435` sets `svc.status="success"` **inside** the `with`, so a worker that returns an empty/garbage result is staged as success. Status reflects "no exception", not "produced valid output". |
| C.8 | `fault_isolator.py:41-48` | `_write_meta` is a non-atomic `write_text`. A crash mid-write yields `"corrupt"` (`:67`) → the stage is skipped and **the worker's output is dropped silently** (`skipped` counter never inspected by foreman). |
| C.9 | `foreman.py:319-320` | `merge_stats` is printed, never checked. `{"merged": 0, "skipped": 7}` prints and proceeds to `status = "success"`. |
| C.10 | `merger.py:113-116` | Port remap `while new_port in used` can walk into another service's *declared* port (only checks `used`, populated in iteration order), producing a fresh collision for a service processed later. |

---

## 2. The principle

**A merger may repair, or it may refuse. It may never substitute.**

Three outcome classes, and no fourth:

| Outcome | Meaning | Ships? |
|---|---|---|
| `MERGED` | Real gameplay bundled, imports resolved | Yes |
| `MERGED_DEGRADED` | Real gameplay bundled, non-fatal repairs applied (listed) | Yes, with manifest |
| `MERGE_FAILED` | Could not produce the user's game | **No.** Returns diagnosis |

Snake is deleted as a deliverable. It has one legitimate use: as a **test fixture** for the play
gate (the "known-playable" golden fixture from the gate review). Move it to
`tests/fixtures/playable_snake.js` and let the play-gate self-test consume it. It must never be
reachable from a user build path.

Rationale: a `MERGE_FAILED` with "unresolved: `phaser-shim` in `player_controller/main.ts:1`" is
actionable in seconds. A silently-substituted snake cost you a full debugging session to
discover the real game was never in the ZIP.

---

## 3. Redesign: resolution as a real pass, not regex touch-ups

Replace the ad-hoc `_fix_imports` + alias improvisation with an explicit **module graph**
resolved once, before any bundling.

### 3.1 Build a resolution index

```
ModuleIndex:
  by_path:     normalized path -> Module
  by_basename: "PlayerController" -> [paths]     # ambiguity is detected, not guessed
  exports:     path -> {default: bool, named: [..]}
  imports:     path -> [{specifier, kind: default|named|namespace, line}]
```

Requirements this fixes directly:
- **Normalize every joined path** with `posixpath.normpath` (A.1, A.2). One helper, used by every
  pass — this single fix makes the default-export synthesis start firing.
- **One extension-resolution function** shared by all passes (A.9): `.js .mjs .ts .tsx .jsx`,
  `/index.*`, and JS↔TS substitution.
- **Parse exports once**, covering `export class/function/const`, `export { A, B as C }`, and
  `export default` (A.5).
- **Ambiguous basename = error, not a guess** (A.10). Two `main.ts` → report both, pick by
  declared entrypoint or fail with a clear message.

### 3.2 Resolve specifiers by class

| Specifier | Resolution |
|---|---|
| Relative (`./x`, `../y/z`) | normpath → index lookup → rewrite if it resolves elsewhere |
| Sibling unit id (`core-gameplay`) | kebab↔snake bridge, **both directions**, generated for every unit dir regardless of underscores (A.7) |
| `phaser` | external, provided by shim/CDN |
| **`phaser-shim`** | **alias to the emitted `./phaser-shim.js`** (A.6) — register the shim in the alias map at the moment it is created, not in a separate later pass |
| Unknown bare | hard error with file + line |

Fix A.6/A.7 structurally: the alias map must be a **first-class output of the entrypoint pass**,
consumed by the bundle pass. Today one pass invents `phaser-shim.js` and the other has never
heard of it. Same for unit aliases — build them unconditionally, keyed off actual specifiers
found by `_bare_js_specifiers` (which already exists at `:316` and already collects
`phaser-shim`), not off a dir-name heuristic.

### 3.3 Interop repair (the default-export case)

With normalized keys, the existing synthesis works. Extend it:
- Apply to **`.js`/`.mjs` too** (A.3), not just TS.
- Choose the export by **name match first**, then a sole named export; if there are multiple
  named exports and no name match → report `AMBIGUOUS_DEFAULT` rather than silently picking
  `named_exports[0]` (`:279`).
- Emit each repair into a `MergeManifest` (§5) instead of a bare `print`.

### 3.4 Fail loudly and precisely

`platform` normalization (A.8): match on the engine token (`platform.split("+")[0]`), the same
fix the gate review needs at `verify_l3.py:310`. Worth extracting one shared
`normalize_platform()` — this bug has now appeared in three files.

---

## 4. Redesign: the playability guard moves out

Delete `_gamplay_is_dead_stub` (B.3), the boots-but-unplayable guard (B.4), and the snake
substitution (B.1) from the merger.

Reason: the merger is judging **runtime playability from source text**, and its only remedy is
destructive. The play gate from the previous redesign already answers this question properly —
with a live browser, a passive/active control run, and per-layer evidence.

Correct division:
- **Merger**: does the graph resolve, does it bundle, is the tree internally consistent. Static
  facts, decidable at merge time.
- **Play gate**: is it alive, does it respond, does it progress. Runtime facts, only decidable in
  a browser.
- **Repair loop** (the gap identified previously): a failing play verdict → patch prompt → rebuild
  the owning unit → re-gate.

This is exactly the loop that was missing. A dead-stub gameplay scene should route back to the
unit that authored it with `"scene X: create() draws only a label; no input handler, empty
update()"` — not be swapped for snake. And note B.2: the merger's own comments document the
generator defect. That signal belongs in the repair loop, where it can actually fix the cause.

---

## 5. The MergeManifest (replaces silent behavior)

Every merge emits a structured result. Not a file inside the deliverable (B.5) — a build artifact
alongside it.

```json
{
  "outcome": "MERGED | MERGED_DEGRADED | MERGE_FAILED",
  "boot": {"chosen": "core_gameplay/main.ts", "candidates_tried": 3,
           "rejected": [{"path": "ui_system/main.ts", "reason": "unresolved: phaser-shim"}]},
  "repairs": [
    {"kind": "default_export_synthesized", "path": "player_controller/PlayerController.ts",
     "symbol": "PlayerController", "importer": "core_gameplay/game.ts"},
    {"kind": "alias", "from": "phaser-shim", "to": "./phaser-shim.js"}
  ],
  "unresolved": [
    {"specifier": "phaser-shim", "importer": "player_controller/main.ts", "line": 1,
     "class": "bare_unregistered"}
  ],
  "collisions": [{"path": "services/a/config.py", "winner": "auth", "losers": ["world"]}],
  "integrity": {"passed": false, "errors": [...]},
  "blocking": true
}
```

`MERGE_FAILED` propagates: no ZIP, no `status: success`, and the manifest is the patch prompt for
the repair loop. `unresolved[].class` gives the repair loop a target type
(`bare_unregistered` → alias bug in pipeline; `missing_module` → unit must emit the file).

---

## 6. Foreman / fault-isolator fixes

These are outright bugs; no design needed.

1. **Fix the `merger.merge` call** (C.1). Correct the signature, drop `await` (or make it async).
   Currently every multi-service build ships with no compose, no `.env.example`, no README — and
   reports success. This is likely biting every multi-service job right now.
2. **Stop swallowing merge failure** (C.1, C.3). `except Exception → print(warning)` then
   `status = "success"` must become: record the failure, set `status = "merge_failed"`.
3. **Check `merge_stats`** (C.9). `merged == 0` or `skipped > 0` is a build failure, not a
   `print`.
4. **Collision detection in `merge_successful_stages`** (C.5). Detect same-relpath writes from
   two stages; record in the manifest; fail on conflicting content.
5. **Path containment** (C.6). Resolve `dest` and assert it is inside `target_dir` before copy.
6. **Atomic stage meta** (C.8). `write_text` to a temp file + `os.replace`. Corrupt/missing
   status must be a hard error, never a silent skip of a worker's entire output.
7. **Stage success requires output** (C.7). `__exit__` should mark success only if the stage wrote
   ≥1 non-meta file; move `svc.status = "success"` outside the `with`, after validation.
8. **Pick one merge path** (C.4). `fault_isolator` copies files; `merger` produces orchestration
   artifacts. Make that ordering explicit and single-owner, or the dead call at `:328` will keep
   pretending to run.
9. **Port remap** (C.10): reserve all declared ports before remapping any.

---

## 7. Phased plan

**Phase 0 — the one-line class of fix (do first, today)**
- `normpath` in the default-export pass (A.1). This alone makes error #2 disappear.
- Register `phaser-shim` in the alias/external set (A.6); build aliases unconditionally (A.7).
- Fix the `merger.merge` signature (C.1) and stop reporting success on merge failure (C.3, C.9).
- *Outcome:* build `d03fb65f` bundles the real game, and multi-service builds get their compose
  back.

**Phase 1 — delete the fabrication**
- Remove snake from all build paths; move to `tests/fixtures/`. Introduce the three outcomes and
  `MergeManifest`. Move `__INTEGRITY_REPORT__.json` out of the deliverable and make errors
  blocking (B.5, B.6).
- *Outcome:* a merge that cannot produce the user's game says so.

**Phase 2 — the resolution pass**
- `ModuleIndex`, shared normalization + extension resolution, `normalize_platform()` (A.8-A.10,
  A.3, A.5), ambiguity as error.
- *Outcome:* the whole class of "unresolved import → wrong outcome" is closed, not patched
  case-by-case.

**Phase 3 — hand playability to the gate**
- Delete the source-text playability guards (B.3, B.4); route dead-stub scenes into the repair
  loop from the gate redesign.
- *Outcome:* one owner for "is it playable", with runtime evidence and a repair path.

**Phase 4 — fault-isolator hardening**
- C.5-C.8: collisions, containment, atomic meta, output-validated success.

---

## 8. What not to do

- **Don't just fix the two reported errors.** They are instances of A.1/A.6; the next unresolved
  specifier ships snake again. Phase 0 buys you this build, Phase 1-2 buys you the class.
- **Don't keep snake as a "safety net."** It converts a loud, fixable failure into a silent wrong
  deliverable — the single most expensive failure mode in both reviews.
- **Don't add more regex guards for playability.** `_gamplay_is_dead_stub` already decides
  whether to destroy a real game based on whether it mentions `paddle`. Runtime questions need a
  runtime oracle.
- **Don't leave `except Exception → print → continue` around merge or integrity.** Three
  independent silent-success paths in this pipeline (`:97`, `foreman:337`, `service.py:418`) all
  share this shape.
