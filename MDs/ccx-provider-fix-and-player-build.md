# CCX — Task: Provider Stack Fix + In-Browser Player Build
## Read and write access, as established. Two distinct tasks below — do not conflate them, report on each separately.

---

## Preamble

This is not a full re-audit like the verifier redesign pass. These are two specific, scoped tasks:

1. **A bug to trace and fix** — the LLM provider stack resolving to Groq instead of Fireworks
2. **A feature to build** — the in-browser player for Godot and Phaser, which was scoped in the launch plan but never actually implemented

Treat these as separate work items with separate reports. Do not let one block the other unless a real dependency exists.

**Dependency installation is explicitly authorized.** Both tasks may require system-level or package-level dependencies that aren't currently installed — a Godot export template, a specific Godot binary version, Node/npm packages for the embed serving layer, `gitleaks` or similar for anything referenced, browser dependencies for headless testing, etc. Install whatever is genuinely needed to complete the task properly. Do not stop and report BLOCKED for a missing dependency without first attempting to install it. Only report BLOCKED if installation itself fails (e.g. no network access, a package genuinely doesn't exist, a system-level constraint that can't be resolved) — in that case, report exactly what was attempted and why it failed, not just "dependency missing."

Log every dependency installed in the final report under a new "Dependencies Installed" section, so there's a record of what the environment now requires that it didn't before.

---

## Task 1 — Provider stack bug: Groq resolving instead of Fireworks

**The problem:** Fireworks is configured as first-priority provider, but the running system resolves to Groq instead, observed directly rather than assumed.

**What to do:**

1. Trace the actual provider selection logic — likely in a provider router/client config file (`core/llm_providers.py`, `conductor/model_router.py`, or similar — find the real file, don't guess the name).
2. Determine why the priority order isn't being respected. Check specifically for:
   - A hardcoded fallback that fires before checking configured priority
   - A config load order bug (e.g. Groq's client initializes and registers before Fireworks's config is read)
   - A stale cached provider selection that never re-reads config
   - A silent exception in the Fireworks client that triggers fallback without logging clearly — this is the most likely culprit given the fallback happens invisibly rather than with an error surfaced anywhere
3. Fix the root cause. Do not just reorder a list if the actual bug is deeper (e.g. if Fireworks's client silently fails auth and falls back, fix the auth/error-surfacing, don't just force priority and leave the silent failure in place).
4. **Check whether CC4's and CC5's already-completed work from the live functionality check was built using Groq when it should have used Fireworks.** If so, identify which specific files/units were affected. This does not automatically mean redoing their work — flag it, note whether the output quality is actually a problem or just a provider-attribution discrepancy, and let a human decide whether a rebuild is warranted.
5. Add a real regression check: after the fix, trigger one real build and confirm via the actual outbound API call (not the config file, which can be stale) that Fireworks is genuinely the provider used.

**Report to:** `data/integration_audit/CCX_PROVIDER_FIX_report.md`

```markdown
## Provider Stack Fix — {timestamp}

### Root cause found
{exact file, exact bug mechanism}

### Fix applied
{what changed}

### CC4/CC5 impact assessment
{were they built on Groq? does it matter? recommendation}

### Regression check
{PASS/FAIL — real outbound call evidence}

### Dependencies installed
{list, or "none required"}
```

---

## Task 2 — In-browser player: Godot and Phaser

**The gap:** the launch plan specified that users should be able to play built games directly within Prosper — an embedded player, not just a download. This was scoped for Godot (WASM export) and Phaser (already web-native) specifically, with Roblox handled separately via one-click publish (out of scope for this task) and Pygame explicitly deferred to download-only for v1 (also out of scope for this task).

**This has not been built yet.** CCX is being asked to build it now, not just verify it.

### Phaser — should be the simpler of the two

Phaser output is already a web build by nature. The gap is likely just wiring, not generation:

1. Confirm what a completed Phaser build's output directory actually contains (`index.html`, JS bundles, assets) — read a real completed Phaser build from the game matrix if one exists yet, or generate a minimal test one if not.
2. Build the embed: the Files page needs to serve that build's `index.html` inside an iframe (or equivalent sandboxed embed) pointed at the correct static file path for that specific completed job.
3. Handle asset path resolution — Phaser builds reference relative asset paths; confirm those resolve correctly when served from wherever Prosper stores build output, not just when opened directly from the build directory.
4. Add a real test: build a real Phaser game (or use one already produced by the game matrix), confirm it actually loads and is interactive inside the embed, not just that the iframe renders without erroring.

### Godot — the harder one, needs an actual export step added to the pipeline

Godot does not export to WASM/HTML5 by default as part of the current build — this needs to be added:

1. Confirm whether `godot --headless --export-release "Web"` (or the equivalent export preset command for the Godot version in use) currently runs anywhere in the pipeline. It almost certainly does not — this is new scope, not a hookup of something already there.
2. Add the web export as a step in the build pipeline, likely inside `integrator.py` or wherever final packaging happens, triggered after the native project build succeeds and passes verification. The web export should not block or replace the native project output — both should exist in the final ZIP/output directory.
3. Confirm the Godot project has (or generate) an `export_presets.cfg` entry for the Web preset with reasonable defaults — this needs to exist for headless export to work at all.
4. Wire the resulting WASM/JS/HTML output into the Files page the same way as Phaser — served via iframe/embed pointed at the exported `index.html`.
5. **Known risk to check for, not assume away:** Godot WASM exports are sensitive to browser compatibility (SharedArrayBuffer requirements, COOP/COEP headers) and can silently fail to load with no error shown to the user. Confirm the serving mechanism sets the correct response headers (`Cross-Origin-Opener-Policy`, `Cross-Origin-Embedder-Policy`) — if these aren't set, the embed will show a blank canvas with no indication why.
6. Add a real test: build a real Godot game (or use one from the game matrix), confirm the web export actually completes, confirm the embed actually loads and is playable — not just that the export command exits 0.

### What NOT to do in this task

- Do not build Roblox's one-click publish — separate, already scoped elsewhere
- Do not build Pygame in-browser play — explicitly deferred to download-only for v1
- Do not attempt this for games that already failed their native build/verification — the player only needs to work for games that reached APPROVED

**Report to:** `data/integration_audit/CCX_PLAYER_BUILD_report.md`

```markdown
## In-Browser Player Build — {timestamp}

### Phaser embed
- Status: [BUILT/PARTIAL/BLOCKED]
- Real test result: {evidence}

### Godot web export
- Export step added to pipeline: [YES/NO] — {file/location}
- export_presets.cfg Web preset: [EXISTS/CREATED]
- COOP/COEP headers set correctly: [YES/NO]
- Real test result: {evidence — did it actually load and play, or blank canvas}

### Dependencies installed
{list, e.g. Godot export templates, npm packages, system libraries — or "none required"}

### Known limitations / follow-up needed
{anything not fully resolved}
```

---

## Completion criteria

Both tasks done when their respective reports exist with real evidence — a real build actually loading and playing inside the embed, not just "the code should work." If either task is genuinely blocked by something outside CCX's scope (e.g. a missing system dependency for Godot export), report BLOCKED with the specific blocker rather than a partial silent workaround.

These two tasks can run in either order or in parallel within the same CCX session — they don't depend on each other. Do not proceed to the CC0–CC9 post-CCX phase document until both are reported done or explicitly BLOCKED with reasons.
