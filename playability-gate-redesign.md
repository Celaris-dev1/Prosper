# Playability Gate Redesign — "can the agent actually play it?"

Scope: `conductor/service.py`, `conductor/verify_l3.py`, `conductor/verification_wiring.py`,
`core/game_verifier.py`, `scripts/verify-play.cjs`.

---

## 0. TL;DR — the motion assertion is the *third* most important fix

Your diagnosis ("L3/L4 test render, not animate") is correct but incomplete. Before adding a
motion check, two structural problems make any new assertion cosmetic:

1. **The play gate's verdict is discarded.** `service.py:415` sets `ok = False` on
   `not-playable`, but `_run_post_merge_verification` has **no `return` statement** — it
   returns `None`. All three callers (`service.py:210`, `:817`, `:850`) `await` it and ignore
   the result; `continue_build` then `return True` unconditionally (`:851`). The "HARD FAIL"
   is a `print()`. Nothing downstream ever fails.
2. **For a tier-1/2 single game, L3 and L4 never run at all.**
   `verification_wiring.py:781` gates L3 on `tier >= 2`, `:791` gates L4 on `tier >= 3`.
   You said typical runs are tier 1–2. So on a small game the *only* post-merge check that
   executes is `_verify_browser_playable` — whose verdict is thrown away per (1).

So today, for a small game: **there is no post-merge gate.** Adding a motion assertion to L3/L4
would add it to code paths that don't execute, feeding a verdict that isn't read.

Third: yes, add the liveness assertion — but the design below replaces the current motion
oracle rather than extending it, because the existing one is broken in a way that makes it
always pass (§1.4).

---

## 1. Verified findings

| # | Where | Finding | Effect |
|---|---|---|---|
| 1.1 | `service.py:404-419` | `ok = False` never returned; function returns `None` | Gate cannot fail a build |
| 1.2 | `wiring.py:781,791` | L3 tier≥2, L4 tier≥3 | Small games get no L3/L4 at all |
| 1.3 | `verify_l3.py:310` | `if ir_platform and ir_platform != "phaser": return SKIP(code 0)` — but `service.py:319` forwards `"phaser+js"` | **`boot_phaser_headless` always self-skips.** L3's canvas check never runs on your builds |
| 1.4 | `verify-play.cjs:397` | `now.scenes !== prevState.scenes` compares two *distinct array objects* → always `true` | `sawMotion = true` for any active scene. The motion check is a no-op |
| 1.5 | `verify-play.cjs:472-477` | Freeze was caught by the **boot-stub / scene-transition** branch, not by motion | A freeze *after* reaching GameScene passes today |
| 1.6 | `verify_l3.py:569-597` | `_run_*_golden_path()` → `print(); return True` | Golden path is a fabricated PASS |
| 1.7 | `verify_l3.py:498-522` | `probe_service_boundary` → `"Mock: simulate successful probe"` | Cross-service probes are fake — the multi-service story is unverified |
| 1.8 | `verify_l3.py:663` | `frame_time_ms = 15.0  # simulated` | Frame budget is fabricated |
| 1.9 | `verify_l3.py:463` | `boot_roblox_test_place` → `"(simulated)"` | Roblox boot fabricated |
| 1.10 | `wiring.py:196-342` | `verify_l4_adapter` takes **no screenshot**; builds a text prompt from source via `extract_code_for_judge(..., "python")` | L4 in the conductor path is a *code review*, not vision. The Gemini-vision code you cited (`game_verifier.py:501`) lives in `GameVerifier`, which the conductor path never calls |
| 1.11 | `wiring.py:289` | `l3_result = LevelResult(verdict="NOT_RUN")` synthesized | L4 judges without runtime evidence, then its verdict gates tier 3 |
| 1.12 | `wiring.py:241` | `extract_code_for_judge(unit, unit_dir, "python")` hardcoded | Phaser/JS game judged as Python |
| 1.13 | `verify-play.cjs:409` | Loop vision gated on `process.env.API_KEY_VISION`, but primary provider is `GEMINI_API_KEY` | Gemini-only config ⇒ vision never runs despite `ARMED` banner |
| 1.14 | `verify-play.cjs:414` | `if (v.move)` — `parseVision` returns `moving` | Dead branch |
| 1.15 | `verify-play.cjs:478-490` | Vision can **upgrade** a no-motion FAIL to pass | Weakest signal has override authority over the strongest |
| 1.16 | `verify-play.cjs:79-91` | `pixelDiffRatio` diffs **PNG-compressed bytes**, not pixels | Compression shifts read as motion; small real motion reads as none. Not a valid oracle |
| 1.17 | `verify-play.cjs:96` | `screenshot({ animations: 'disabled' })` in the motion sampler | Actively suppresses the thing being measured |
| 1.18 | `service.py:687-693, 414` | `error` / `harness-error` / `not-run` are **not** in the hard-fail set | Timeout or crash of the harness ⇒ silent pass (fail-open) |
| 1.19 | `service.py:418-421` | Whole block wrapped in `except Exception: print("non-blocking")` | Any exception in the gate degrades to a log line |
| 1.20 | `service.py:650` | Play test serves `units_dir` as a **static file tree** — no backends started | A multi-service game's API calls 404. Multi-service play is untestable today |
| 1.21 | `verify_l3.py:928-937` | `_get_health_url` hardcodes `:8001/:8002/:8003` by substring match on service id | Breaks for any other topology |
| 1.22 | `verify-play.cjs:437-443` | `hasPhysicsInput` computed, printed, **never used in a verdict** | Available evidence discarded |
| 1.23 | `verify_l3.py:340` | L3 loads `file://index.html`; ES-module import maps + fetch fail under `file://` | L3 boot would not reproduce the served environment even if it ran |
| 1.24 | `verify_l3.py:342-352` | `canvas.getContext('2d')` on a Phaser **WebGL** canvas returns `null` → `canvas_painted=false` | If 1.3 were fixed naively, L3 would false-FAIL every WebGL build |

---

## 2. The model: three layers of evidence

"Playable" is not one predicate. Use three, in order. Each is a separate verdict field.

| Layer | Question | Passes | Fails |
|---|---|---|---|
| **L-A Liveness** | Is the loop ticking? | rAF count rises, `update()` invoked, canvas hash changes | Frozen frame, dead loop, exception-killed `update` |
| **L-B Agency** | Does *my input* change the world? | Input delivered **and** state delta exceeds the no-input baseline | Attract mode / cutscene (alive but ignores player), input never reaching the canvas |
| **L-C Progress** | Can a declared goal state be reached? | A declared progress signal changes (score / scene advance / objective flag) | Movable but nothing ever happens; unreachable gameplay scene |

Mapping to your incidents:
- The frozen "2 green squares" build → fails **L-A**.
- A build that boots into GameScene and animates a background but ignores keys → passes L-A,
  fails **L-B**. Today this passes everything.
- A build where you can move but score never increments and the win state is unreachable →
  fails **L-C**. Today this passes everything.

Key rule: **vision may only downgrade, never upgrade.** It is corroboration and human-readable
explanation, not a pass condition. Invert `verify-play.cjs:478-490`.

---

## 3. Runtime probe — measure, don't infer

Stop inferring motion from screenshot bytes. Attach an in-page probe *before* the game boots
(`page.addInitScript`, so it wraps rAF before the engine captures it) exposing `window.__probe`.

Collected signals:

```js
window.__probe = {
  frames,            // requestAnimationFrame invocations (wrap rAF)
  steps: {SceneKey: n}, // per-scene update() invocations (hook Phaser scene update)
  canvasHash: [...], // 32x32 downsample hash, sampled INSIDE a rAF callback
  scenes: [{key, t}],// transitions with timestamps
  inputSeen: {keydown: n, pointerdown: n}, // listeners the GAME registered actually firing
  errors: [...]      // window.onerror + unhandledrejection
}
```

Notes that matter:
- **Canvas hash, not PNG diff.** `drawImage(gameCanvas, 0,0, 32,32)` into an offscreen 2D canvas
  then `getImageData` → cheap stable hash. Works for WebGL (reads the composited canvas) where
  `getContext('2d')` returns `null` (fixes 1.24). Sample inside rAF to avoid the
  `preserveDrawingBuffer` clearing problem.
- **`inputSeen` separates two failure modes** the current harness conflates: *input never
  reached the game* (focus / canvas not focused / listener on wrong element) vs *input reached
  it and was ignored* (logic frozen). Today both look identical.
- Engine-agnostic: rAF + canvas hash cover Three.js, vanilla canvas, DOM games. Phaser
  `steps` is the bonus path when `window.game` exists.
- Drop `animations: 'disabled'` from the sampler (1.17). Keep it only for the vision snapshot.

### The control run (kills the attract-mode false pass)

Run two windows against the same page:
- **Passive window** (~1.5 s): no input. Record `frames`, `canvasHash` change count, `steps`.
- **Active window** (~2.5 s): input burst. Record the same.

Then:
- `L-A` = passive `frames` rising **and** ≥ N distinct canvas hashes (a frozen loop can still
  tick rAF while drawing nothing — require both).
- `L-B` = `inputSeen > 0` **and** (`scene transition` **or** active-delta materially exceeds
  passive-delta **or** a tracked state var changed only in the active window).

This is the assertion you were reaching for, made falsifiable: a static frame fails L-A, and a
self-animating frame that ignores the player fails L-B.

---

## 4. Small / single-service — the **Solo Play Gate**

Runs at **tier ≥ 1** for every browser-native build. This is the primary gate for small games,
not an extra.

```
serve merged tree (http, not file://)
  → launch chromium, probe attached pre-boot
  → 1. BOOT     canvas present + first frame within budget      → else NO_BOOT
  → 2. L-A      passive window: frames↑ and canvasHash changes  → else FROZEN
  → 3. L-B      input burst vs passive baseline; inputSeen > 0  → else UNRESPONSIVE
  → 4. L-C      declared gameplay scene reached (scenes.json)
                + ≥1 declared progress signal changed           → else NO_PROGRESS
  → 5. VISION   corroborate only; may downgrade, never upgrade
  → emit PlayVerdict{...}
```

Reuse what already works: `scenes.json` (`service.py:538-602`) is the right contract source —
keep the "shipped-boot reality supersedes declared" behavior at `:585`. Extend each scene entry
with an optional `progress` descriptor (`{"kind":"score","path":"scene.score","direction":"up"}`)
so L-C is declarative instead of genre-hardcoded.

Also fix, in the same pass: 1.4 (identity comparison), 1.13 (vision env gate), 1.14, 1.16, 1.22
(feed `hasPhysicsInput` into L-B as supporting evidence).

---

## 5. Large / multi-service — the **Session Play Gate**

The blocker is 1.20: the play test serves a static directory. A multi-service game cannot be
played against a static file server, so no assertion added inside the browser can help until
the environment is actually brought up.

### 5.1 Environment bring-up (replaces the static server)

```
if docker-compose.yml exists → docker compose up -d
else                         → process supervisor: one uvicorn per backend unit,
                               dynamic port allocation, ports injected into the
                               frontend's runtime config / import map
+ static frontend server on the merged tree
```

Requirements:
- **Readiness by discovery, not by hardcoded ports.** Replace `_get_health_url`
  (`verify_l3.py:928`) with per-service manifest/OpenAPI discovery — the allocated port is
  known by the supervisor, and `/openapi.json` (already used at `verify_l3.py:857`) enumerates
  real routes. Poll readiness; never `sleep`.
- **Teardown is mandatory and must run on every exit path**, including timeout. The current
  `finally` only terminates the static server (`service.py:710-715`).

### 5.2 Real cross-service probes (replaces the mock at 1.7)

For each declared boundary, call the generated client and assert the response conforms to the
contract in the registry. A probe that cannot execute is `INCONCLUSIVE` → treated as FAIL at
tier ≥ 2. Never synthesize a pass string.

### 5.3 Journey, not "golden path" stubs (replaces 1.6)

Replace `_run_platformer_golden_path()` and siblings with a declarative `journey.json` executed
by the play agent. Generic shape:

```json
{
  "steps": [
    {"act": "http.post", "route": "/register", "expect": [200, 409]},
    {"act": "http.post", "route": "/login", "capture": "token"},
    {"act": "browser.load", "auth": "token"},
    {"act": "browser.input", "keys": ["ArrowRight"], "hold_ms": 400},
    {"act": "assert.client", "signal": "position.x", "changed": true},
    {"act": "assert.server", "route": "/player", "field": "x", "matches": "client"},
    {"act": "browser.reload"},
    {"act": "assert.persisted", "field": "x"}
  ]
}
```

### 5.4 The assertion that actually distinguishes multi-service

**Cross-surface agreement.** After a client action:
1. the client state changed (browser probe), **and**
2. the server reflects it (read-back through the API), **and**
3. it survives a reconnect (reload → state persists).

This is what separates a genuinely wired multi-service game from a frontend with fake local
state that would pass every single-process check. It is the multi-service analogue of the
motion assertion.

### 5.5 Tier 3+ resilience (optional, where "large game" quality lives)

Kill one non-critical service mid-session; the client must degrade (error surface / retry), not
white-screen. Restore; the session must recover. Also replace the simulated frame budget (1.8)
with real `frames`-derived p95 from the probe — that number now exists for free.

---

## 6. Wiring — make the gate actually gate

This is the part without which nothing above matters.

1. **Return a verdict.** `_run_post_merge_verification` → returns
   `PostMergeVerdict{passed, l3, l4, play, blocking_reasons[]}`. Update all three call sites
   (`:210`, `:817`, `:850`); `continue_build` must propagate failure instead of `return True`.
2. **Close the fail-open (1.18).** Treat `error`, `harness-error`, `not-run`, and subprocess
   timeout as **INCONCLUSIVE = blocking** for browser-native platforms at tier ≥ 1. A gate that
   could not run has not passed.
3. **Narrow the blanket catch (1.19).** `except Exception → print(non-blocking)` may wrap only
   genuinely optional steps (entrypoint synthesis, scenes emission). The play gate's own
   failure must surface as a verdict, not a log line.
4. **Reorder: play gate before L4, and feed it in.** Replace the synthesized
   `l3_result = NOT_RUN` (1.11) with the real L3 + play evidence, so L4 judges a playtest
   transcript rather than source text. Fix the hardcoded `"python"` (1.12).
5. **Re-tier.** Play gate: tier ≥ 1 (hard, browser-native). L3: tier ≥ 1 for browser builds,
   ≥ 2 for multi-service. L4 quorum: unchanged at ≥ 3.
6. **Fix or retire L3's Phaser boot.** Either fix the normalization (1.3) *and* the WebGL
   context read (1.24) *and* serve over http instead of `file://` (1.23) — or delete
   `boot_phaser_headless` and let the play gate own browser verification. Deleting is
   defensible: it would be a strict subset of L-A. A check that silently self-skips is worse
   than no check, because it reports `PASS`.
7. **Delete the fabricated passes** (1.6–1.9). Return `SKIP`/`INCONCLUSIVE` with an honest
   reason. A simulated pass is an actively harmful signal.

---

## 7. Verdict schema

One shape for both gates, persisted as the `browser.play` event (already wired at
`service.py:405`, currently unread):

```json
{
  "verdict": "PLAYABLE | NO_BOOT | FROZEN | UNRESPONSIVE | NO_PROGRESS | SCENE_MISMATCH | INCONCLUSIVE",
  "layers": {
    "boot":     {"pass": true,  "first_frame_ms": 820},
    "liveness": {"pass": true,  "frames_passive": 91, "hash_changes": 44},
    "agency":   {"pass": true,  "input_seen": 12, "delta_active": 0.31, "delta_passive": 0.02},
    "progress": {"pass": false, "signal": "score", "observed": "unchanged", "budget_ms": 8000}
  },
  "session": {"services_up": ["auth","world"], "journey_steps": 8, "journey_failed_at": 6,
              "cross_surface": {"client": 340, "server": 0, "agree": false}},
  "vision": {"text": "SCORE 0", "agrees_with_layers": true},
  "blocking": true,
  "reason": "progress: score never changed under 8s of directed input"
}
```

`INCONCLUSIVE` is blocking. `blocking` is computed from tier, not from vibes.

---

## 8. Phased plan

**Phase 1 — make the existing gate real (highest value, smallest diff)**
- Return + propagate the verdict (§6.1); close fail-open (§6.2); narrow the catch (§6.3).
- Fix `verify-play.cjs` 1.4, 1.13, 1.14, 1.15.
- Delete the fabricated passes (1.6–1.9).
- *Outcome:* today's freeze class fails the build for real, and no check lies.

**Phase 2 — the probe + solo gate**
- `addInitScript` probe (§3); passive/active control runs; L-A/L-B/L-C verdict; retire
  `pixelDiffRatio` (1.16, 1.17).
- Resolve `boot_phaser_headless` (§6.6).
- *Outcome:* an in-scene freeze and an input-ignoring build both fail. This is where your
  motion assertion lands — as a measured layer, not a heuristic.

**Phase 3 — session gate for multi-service**
- Environment bring-up + discovery-based readiness (§5.1); real boundary probes (§5.2);
  `journey.json` (§5.3); cross-surface + persistence assertions (§5.4).
- *Outcome:* "does the whole thing wire together" becomes verified instead of mocked.

**Phase 4 — quality**
- L4 judges the play transcript (§6.4); real frame budgets; tier-3 fault injection (§5.5).

---

## 9. What not to do

- **Don't add the motion check to L3/L4 first.** Those paths don't run at tier 1–2 (1.2), and
  L3's Phaser branch self-skips (1.3). It would be an assertion in dead code.
- **Don't make vision a pass condition.** It is the least reliable signal, it currently has
  override authority (1.15), and in the conductor path it isn't even wired to a screenshot
  (1.10).
- **Don't keep PNG-byte diffing** as the oracle (1.16). Any threshold tuned on it is tuned on
  compression noise.
- **Don't let a harness crash mean pass** (1.18). Most future regressions will surface as
  harness instability first.
