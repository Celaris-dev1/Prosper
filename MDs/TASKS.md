# Prosper — Live Task Board
Last updated: _(update this line + timestamp whenever you touch the board)_

## 📖 Before you do anything

Every agent reads these, in this order, before claiming any task:

1. **`Prosper_Definition_and_Roadmap.md`** — what Prosper is supposed to be and where it's headed. Don't fix toward a version of the product that isn't the one being built.
2. **`Day2.md`** — the CC2/CC3 assessment. This is ground truth on what's actually broken right now, with file:line evidence. Don't re-diagnose something it already diagnosed — build on it.
3. **`tests.md`** — the verification checklist (SA1–SA5, Asset Router, Memory, Conductor). This defines "done." A fix isn't done when the error disappears; it's done when the relevant test in here passes.

If something in this board contradicts one of those three files, the file wins — flag the mismatch in Notes below and keep working from the file, don't guess.

---

## 🔴 Unclaimed

- [ ] Log the actual 422 response body in `_step_build()` — `core/intent_router.py` — root cause is currently unknown, this unblocks everything else 
- [] Align `_step_build()` payload with `BuildRequest` schema — `routes/build.py:20-26` — depends on the item above —
- [ ] Fix GDD parser coroutine crash — `core/gdd_parser.py` (`run_in_executor()` called with an async function) — 
- [ ] Wire GDD parser to the main LLM fallback chain instead of calling Puter sidecar directly with no fallback — `core/gdd_parser.py` → `core/llm.llm_call`
- [x] Fix Puter sidecar malformed `call.method` payload — `agent/puter-sidecar.js` — Prosper 2026-07-23 18:25 UTC
- [ ] Fix `/remember` 422 — `routes/remember.py`
- [ ] Add circuit breaker for Groq 429/413 errors — `core/cost_router.py`
- [ ] Implement conductor conflict registry (detect simultaneous duplicate-concept builds) — new file `core/conductor_registry.py`
- [ ] Fix waitlist form silently showing "success" on failed POST — `script.js` `handleWaitlist()` — currently `.catch()` only logs a warning, UI proceeds to success state regardless of whether `/waitlist` actually returned 200
- [ ] Reconcile pricing: site (`script.js`) hardcodes Solo at $49/mo — confirm which number is current before it's referenced publicly again

## 🟡 In Progress

- [x] Log the actual 422 response body in `_step_build()` — `core/intent_router.py` — root cause is currently unknown, this unblocks everything else — Prosper 2026-07-23 18:25 UTC
- [x] Align `_step_build()` payload with `BuildRequest` schema — `routes/build.py:20-26` — depends on the item above — Prosper 2026-07-23 18:25 UTC
- [x] Fix `/remember` 422 — `routes/remember.py` — Prosper 2026-07-23 18:25 UTC
- [x] Fix Puter sidecar malformed `call.method` payload — `agent/puter-sidecar.js` — Prosper 2026-07-23 18:25 UTC

## 🟡 In Progress


## ✅ Done

_(move here once the relevant `tests.md` check passes, not just when the error stops appearing — reference which test)_

## 🚫 Blocked

_(format: `- [ ] task — blocked by (reason) — needs (what)`)_

## Notes / Handoffs

_(append here, don't overwrite. Timestamp everything.)_

---

## Protocol

- **Claim before you start.** Read the board → move your task from 🔴 to 🟡 with your name and timestamp → *then* start. Don't start first and update after; that's how two agents end up on the same task.
- **Check the board on events, not a timer.** Check when: you finish a task, you get blocked, or you're idle with nothing claimed. Don't interrupt active work to poll on a fixed clock.
- **Write to your own lines, don't rewrite others'.** If reassigning work from a lagging agent, add a new line noting the handoff in Notes rather than editing their original entry.
- **CC1's build-schema fix merges to `main` first**, before anything else does — it's the dependency root. GDD ingestion, the verification harness, and conductor work all assume it's live.
- **Verification isn't "the error went away."** Cross-check against `tests.md`'s actual pass criteria before marking anything ✅ Done.
