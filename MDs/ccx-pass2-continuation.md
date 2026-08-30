# CCX Pass 2 — Continuation Document
**Auditor:** Nemotron 3 Ultra (CCX)  
**Date:** August 8, 2026  
**Codebase:** `/home/prosper/Desktop/Prosper/artifacts/prosper-backend/`  
**Status entering this session:** Tasks 2 and 3 from previous CCX pass pending. Conductor job store error identified as highest priority — added as Task 0.

---

## Context

CCX pass 1 completed clean: 71 tests, 62 passed, 1 skipped (Godot not installed), 0 failed. All 10 canonical pipeline rules confirmed PASS with real code locations. Signed off CLEAN.

CCX pass 2 began with three tasks. Task 1 (provider stack bug) is done:
- Root cause was Fireworks client silently failing and falling back to Groq
- Fixed: fallback removed, error logged and escalated
- DeepSeek V4 Flash 0731 confirmed live at `accounts/fireworks/models/deepseek-v4-flash-0731`

Tasks 2 and 3 were not reached. Since then, a fourth issue was identified and is now the highest priority.

---

## Task 0 — Fix Conductor Job Store Error (HIGHEST PRIORITY)

### What is known
The `/api/conductor` endpoint throws a job store error on build submission. The conductor is the core of Prosper — without it, no game can be built, no verification runs, and the CC0-9 game matrix cannot proceed. This must be fixed before anything else.

### What to do
1. Locate the job store implementation. Based on the architecture, SQLite persistence lives in `conductor/state.py`.
2. Read `conductor/state.py` in full.
3. Read `conductor/game_conductor_route.py` — the `/game/conductor/v2` endpoints — to find exactly where the job store is called on build submission.
4. Reproduce the error. Submit a minimal build request to `/api/conductor` and capture the full traceback.
5. Identify root cause. Common candidates:
   - Database schema mismatch (table or column missing from SQLite file)
   - Pydantic model field mismatch between `GameBuildJob` in `conductor/models.py` and what the store expects
   - Missing DB initialization — store called before `create_tables()` or equivalent runs
   - Path issue — SQLite file path not created/writable at runtime
6. Fix the root cause. Do not patch around it.
7. Write or extend tests in `tests/` to cover job submission → job store → job retrieval round-trip.
8. Run the full test suite. All 62 previously passing tests must still pass. New tests must pass.
9. Report: root cause found, fix applied, file(s) changed, line numbers, test results.

### Hard rule
Do not mark this task done unless a real build submission reaches the queue without a job store error. A passing unit test alone is not sufficient — the route must accept a real request.

---

## Task 2 — Fix Embedding Model

### What is wrong
`core/crystallizer.py` (Crystallizer V28) references `sentence-transformers/text-embedding-3-small`. This model name does not exist on HuggingFace — it is an OpenAI model name incorrectly namespaced. Every vector similarity operation fails with a 401 and falls back to DummyModel, silently breaking all semantic memory retrieval.

### What to do
1. Open `core/crystallizer.py`. Find every reference to `sentence-transformers/text-embedding-3-small`.
2. Replace with `sentence-transformers/all-MiniLM-L6-v2`.
3. Search the entire codebase for any other file referencing `text-embedding-3-small`. Replace all occurrences.
4. Verify `sentence-transformers` is installed and `all-MiniLM-L6-v2` can be loaded. If not installed, install it and document the dependency.
5. Run the memory endpoints: `/memory/stats`, `/memory/inspect`, and the vector similarity route in `routes/memory_browser.py`. Confirm they return real embeddings, not DummyModel fallback output.
6. Run existing memory tests. All must pass.
7. Report: files changed, line numbers, confirmation that DummyModel fallback is no longer triggered.

---

## Task 3 — In-Browser Player

### Overview
The Files page (page 7 of the v1 UI) shows build output and allows download. It also needs an in-browser player so users can play the game without downloading. Two platforms need this: Phaser and Godot.

### Task 3A — Phaser iframe embed

Phaser games produce an `index.html` with the game bundle. The Files page should embed this in an iframe when the build platform is Phaser.

1. Locate the Files page frontend code.
2. Identify where build output files are listed and the download link is rendered.
3. When `platform === 'phaser'` and `index.html` exists in the build output:
   - Render an iframe below the file list pointing to the served `index.html`
   - The backend must serve the build output directory as static files — confirm this route exists in FastAPI, or add it
   - The iframe must have appropriate sandbox attributes: `allow-scripts allow-same-origin`
4. Test with a real Phaser build output if available, or a minimal static `index.html` that renders a canvas element.
5. Report: files changed, route added if needed, confirmation iframe renders.

### Task 3B — Godot WASM export

Godot games need to be exported to web (WASM) for in-browser play. This is more involved and has multiple hard prerequisites that must all be present before any export can succeed.

**Step 1 — Prerequisite checks (run all before touching any code)**

1. Check Godot is installed: `godot --version`. Capture the exact version string (e.g. `4.3.stable`).
2. Check export templates are installed. Templates live at:
   - Linux: `~/.local/share/godot/export_templates/<version>/`
   - The version directory must exactly match the Godot binary version (e.g. `4.3.stable`)
   - Check this path exists and is non-empty.
3. Check the Web template specifically is present. Inside the version directory, look for:
   - `web_release.wasm`
   - `web_release.js` (or equivalent shell files for that version)
   - If these files are missing, the Web export preset cannot function even if other templates exist.

**If any prerequisite is missing:** document exactly what is missing and what is needed to fix it (download URL for templates, exact version required), then skip the rest of 3B entirely. Do not attempt the export. Report clearly in the final report.

**Step 2 — Export pipeline (only if all prerequisites pass)**

1. Add `godot --export-release "Web" <output_path>` as a pipeline step after the Godot build completes, in the appropriate location in `conductor/builder.py` or the integrator.
2. Create or template `export_presets.cfg` with the Web export preset configured. The preset must name the export exactly `"Web"` to match the CLI flag.
3. The WASM output requires two HTTP headers for SharedArrayBuffer support (required by browsers for Godot 4 WASM threading):
   - `Cross-Origin-Opener-Policy: same-origin`
   - `Cross-Origin-Embedder-Policy: require-corp`
   - Add these to the FastAPI static file route that serves the WASM output.
4. Render the Godot web player in the Files page using Godot's exported `index.html` shell in an iframe.

**Step 3 — Report:** Godot installed ✅/❌, export templates found ✅/❌, Web template files present ✅/❌, pipeline added ✅/❌, COOP/COEP headers set ✅/❌. If any prerequisite failed, list exactly what the user needs to install and where to get it.

### Dependency logging
For both 3A and 3B: log every dependency installed during this task to a file at `conductor/player_deps.txt`. Format: one line per dep, `pip install X` or `apt install X` or `npm install X`.

---

## After All Four Tasks — Final Report

Write a file at `ccx-pass2-final-report.md` in the project root. It must contain:

1. **Task 0 — Conductor Job Store**
   - Root cause (exact)
   - Fix applied (files + line numbers)
   - Test results (new + regression)
   - Confirmation: real build submission accepted without error ✅ or ❌

2. **Task 2 — Embedding Model**
   - Files changed (with line numbers)
   - DummyModel fallback eliminated ✅ or ❌
   - Memory endpoints responding with real embeddings ✅ or ❌

3. **Task 3A — Phaser Player**
   - Files changed
   - Static serve route confirmed ✅ or ❌
   - iframe renders ✅ or ❌

4. **Task 3B — Godot Player**
   - Godot installed ✅ or ❌ (version if installed)
   - Export templates found at expected path ✅ or ❌
   - Web template files present (`web_release.wasm` etc.) ✅ or ❌
   - If all prerequisites met: export pipeline added, COOP/COEP headers set ✅ or ❌
   - If any prerequisite missing: exact requirements documented (what, where to download)

5. **Full test suite result**
   - Command run
   - Pass / fail / skip counts
   - Any new failures and their cause

6. **Open issues**
   - Anything discovered during this pass that was not in scope but needs attention
   - Flag severity: blocking / non-blocking

---

## Rules for This Session

- Fix root causes, not symptoms.
- Do not mark a task done unless the fix is verified working, not just written.
- Do not break any of the 62 previously passing tests.
- The conductor job store fix (Task 0) must be confirmed with a real route call, not just a unit test.
- If you discover something that changes the priority order, note it immediately and explain why before proceeding.
- When in doubt, read the code before writing any fix.
