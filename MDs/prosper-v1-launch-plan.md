# Prosper v1 Launch Plan — Final
## 5 days. Everything required to ship, nothing that isn't.

---

## ⚠️ Open question that must be resolved before Day 2 — read this first

**Does Learn actually feed memory that the conductor uses, or is it a standalone research tool riding alongside?**

A direct code trace was run against the current codebase:
- `conductor/builder.py`, `conductor/queue.py`, `core/game_architect.py`, and `core/game_decomposer.py` were grepped for any reference to `crystallizer`, `project_memory`, `learn_state`, or `WorkingMemory`.
- **Zero matches were found.** None of the conductor's build-time code currently reads from the Crystallizer, memory layers, or anything Learn writes to.
- `core/learning.py` does import `WorkingMemory` from `memory/layer2.py` and writes learned crystals there — so Learn genuinely produces memory. It just isn't confirmed that the conductor consumes it.

This means one of two things is true, and the difference changes v1 scope meaningfully:

**(A) The wiring exists somewhere not yet found** — possibly inside `game_architect.py`'s prompt assembly via a different import path, or inside a CC0-merged file not yet grepped, or inside the LLM system prompt itself (memory injected as context text rather than a Python import). If so: confirm the exact file and line, and the v1 checklist below treats Memory→Conductor wiring as **already done**, and only needs a live-check pass to prove it works.

**(B) The wiring genuinely does not exist yet** — Learn and Memory are a complete, real, sophisticated subsystem that currently runs in isolation from the game-building pipeline. If so: this is **new scope**, not a bug fix, and needs to be built this week as its own item — likely a hook in `builder.py`'s prompt assembly that queries the Crystallizer for relevant crystals before generating a unit, the same pattern as CC5's asset router hook.

**Action for today:** before starting Day 2 of this plan, grep the actual current codebase (it has moved since this trace — CC0 through CC5-V2 have all landed) for the same terms, and confirm which of (A) or (B) is true. If (B), add "wire Crystallizer retrieval into builder.py prompt assembly" as an explicit Day 2 task before anything else in that day starts, since a Day 4 human test session is much more meaningful if builds are actually informed by accumulated memory.

---

## Final 7 pages for v1

| # | Page | Backend it depends on | Status |
|---|---|---|---|
| 1 | **Chat** | General chat endpoint | Working |
| 2 | **Conductor** | `conductor/` full stack, Game+Code tabs, GamePage nulled into it | In progress — verifier redesign today |
| 3 | **Research** | `/search` (`routes/search.py`) | Wired, needs live-check |
| 4 | **Memory** | `/memory/*` + `/memory/crystals/*` (5 memory layers, vector similarity, graph, contradictions) | Wired, needs live-check, **and the open question above** |
| 5 | **Settings** | Existing settings endpoints | Working |
| 6 | **LLM Providers** | Provider config, keys for Devstral/Nemotron/Fable/Opus/DeepSeek/etc. | Working |
| 7 | **Files** | Build output, download, **and the new in-browser player** | Needs the embed work below |

**Foreman** (not counted in the 7, folds into Conductor's oversight surface) — `/foreman/jobs` approve/reject becomes the Gate UI, **plus** `/run` and `/run/jobs` (the autonomous runner) gets pulled in here per your instruction. One page, two related jobs: approve pending conductor units, and kick off/monitor autonomous multi-step goals.

**Everything else from the original 39 pages is cut for v1** — video pipeline (CapCut/Remotion/BRoll/Render3D/VideoWorkflow/YouTube/Viral), the pre-conductor agentic scaffold (Think/Analyze/Act/Plan — conductor supersedes these), enterprise/ops (Team/System/Master/Database/QA/License/Telemetry/Inspector/Secure/Installer), and redundant-with-conductor pages (Autonomous as standalone/Skills/Learn-as-a-page/Archive/Projects/Design/Scaffold/SetupWizard/Content/BuildPage). Learn's **backend** stays and matters — it just doesn't need its own page; its output surfaces through the Memory page.

**IntegrationsPage** — still unresolved. Confirm whether it's load-bearing for your MCP setup before Day 2. If nothing currently depends on it, cut it too.

---

## Day-by-day

### Day 1 — Today
- Verifier redesign **Part 1** (CC0-V2, CC1-V2, CC2-V2): state machine guard, L1 mechanical checks, L2 sandboxed tests + test-planner-at-decompose-time
- Verifier redesign **Part 2** (CC3-V2, CC4-V2, CC5-V2): L3 integration, L4 judge cage, final wiring
- Resolve the Learn/Memory→Conductor open question above — confirm (A) or (B), and if (B), scope the hook as a Day 2 addition

### Day 2
- **Live functionality check** across all 11 instances (original CC0-CC5 + redesign CC0-V2–CC5-V2), using the drop-in live-check document already written
- If (B) was confirmed on Day 1: implement the Crystallizer retrieval hook in `builder.py`'s prompt assembly — same pattern as CC5's asset router hook (`register_memory_source()`-style), so this doesn't need a new architectural pattern invented from scratch
- Live-check `/search`, `/memory/*`, `/learn/*` specifically — confirm vector similarity returns sensible neighbors, contradictions endpoint correctly flags disagreeing crystals, learn schedules actually fire on their recurrence
- Consolidate: `grep -r "FAIL\|BLOCKED" data/live_check/*.md`, fix everything it surfaces

### Day 3
- In-browser player:
  - Godot → WASM export wired into CC4's integrator, embedded in Files page
  - Phaser → already web-native, wire the embed
  - Roblox → one-click Open Cloud publish (not embedded — physically impossible outside Roblox client)
  - Pygame → decide now: cut from "play in browser" for v1, download-only
- UI restructure: 7 pages wired, GamePage route removed, Code tab inside Conductor, Foreman gets `/run` + `/foreman/jobs`
- Confirm IntegrationsPage fate (keep or cut)

### Day 4
- **Human cold-test session** — someone with zero context on Prosper's internals builds 2-3 games through the real UI with no guidance. This cannot be generated by any AI instance; it's the one category of bug none of CC0 through CC5-V2 or the live-check can find, because every AI instance already knows how the system is supposed to work.
- Fix whatever the human test surfaces
- Record the first video: crash demo (old Prosper 3.2 Celaris Starfighter build, unplayable) vs. working demo (new conductor, verified, playable)

### Day 5
- Buffer for anything from Day 4
- Site copy update — accurate claims only: verification stack, asset router, Roblox support, memory system (once the open question above is resolved either way, the site claim about memory needs to match reality)
- Final polish, ship

---

## Model allocation, unchanged from prior guidance

| Job | Model |
|---|---|
| Verifier redesign implementation | Devstral (CC1-V2/CC2-V2/CC3-V2) + Nemotron 3 Ultra (CC0-V2/CC4-V2/CC5-V2) |
| Structural seam audit (read-only) | Fable 5 or Opus 5 — pick one, not both, not concurrent with active writes |
| In-browser player + UI work | DeepSeek V4 Flash or GLM |
| Mobile debugging via MCP | DeepSeek V4 Flash (confirm you're hitting the 0731 build, not a stale preview via a third-party router) |
| Accio's 9 remaining emails | Reserved for surgical fixes only, not exploratory audits |
| Kimi K3 / MiniMax3 | Not onboarded this week unless something specific breaks and a fresh model is genuinely needed |

---

## What "done" means for v1

1. Verifier redesign Part 1 + Part 2 fully passing, `grep -r "FAIL\|BLOCKED" data/live_check/*.md` returns nothing
2. The Learn/Memory → Conductor question is resolved and documented — either proven wired, or newly wired and live-checked
3. A real Celaris build completes with `VerificationRecord`s on disk for every approved unit
4. 7 pages, Foreman folded in, GamePage gone, in-browser player working for Godot + Phaser, Roblox one-click publish working
5. A human with no prior context successfully builds at least one game through the UI cold, and whatever confused them has been fixed
6. Site copy matches what's actually true, nothing overclaimed
