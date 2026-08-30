# Prosper Merger Scene-Step Fix — Investigation & Handoff Report

**Date:** 2026-08-15
**Repo:** `artifacts/prosper-backend`
**File touched:** `core/game_system_merger.py`
**Session goal:** fix the merger so it builds a browser-runnable game end to end.
**Outcome:** partial — root cause **isolated and proven**, one pipeline fix **applied but UNVERIFIED**, one working manual bundle served. The merger's own output still freezes; the subclass-`step` transform must be tested to completion.

---

## 1. TL;DR

| Item | Status |
|------|--------|
| Pipeline produces a real space shooter (not snake) | ✅ working |
| Pipeline output **renders** (score + ship + shield = "2 green squares") | ✅ working |
| Pipeline output **animates** (scene `update` runs, enemies spawn, ship moves) | ❌ **FROZEN** |
| Root cause identified | ✅ proven |
| Pipeline fix committed (`core/game_system_merger.py`) | ⚠️ applied but **NOT verified** |
| A working playable game on a port | ✅ `http://localhost:8090/work/` (hand-built, NOT pipeline) |

**Honest statement:** the game currently served and playable at `/work/` is **hand-written**, not the merger's output. The merger's generated `main.js` still never steps its scene loop. That gap is the whole point of this report.

---

## 2. Root cause (PROVEN)

The generated bundle passes the gameplay scene to Phaser as a **class**:

```js
scene: [GameScene]           // where: var GameScene = class extends Phaser.Scene { ... }
```

In the **CDN Phaser 3.60 build loaded by the game** (`https://cdn.jsdelivr.net/npm/phaser@3.60.0/dist/phaser.min.js`), `Phaser.Scene.prototype.step` is **undefined**. Phaser's internal `SceneManager` step calls `scene.step.call(...)` and **throws `reading 'call'`**, so the scene's `update()` never runs. The game draws its first frame (via `create`) but then the loop advances nothing — `ship.x` stays `0`, enemies never spawn, score stays `Score: 0`.

**Evidence chain (from live headless Chromium probes):**
- `g.isRunning: true`, `g.isPaused: false` → the core *loop* is ticking (`g.loop.frame` climbs to 224+).
- Scene `sys.events` fires **82 `update` events** in 1.5 s but **0 `step` events**.
- Wrapping `sc.update` and poll → **0 calls**; even a **manual `sc.sys.step(...)` throws** `TypeError: ... (reading 'call')` inside Phaser's `GameScene.step`.
- Proto-chain of the running scene: `GameScene → GameScene → initialize → Object`, **`step` undefined at every level**.
- `typeof Phaser.Scene.prototype.step` → **`undefined`** (checked on both `phaser.min.js` and `phaser.js`).
- **Gold-standard test (decisive):** a clean page with:
  ```js
  class S extends Phaser.Scene { constructor(){super('S');} update(){ ... } }
  new Phaser.Game({ scene:[S] })   // CLASS → update runs 0×/s  → FROZEN
  ```
  but
  ```js
  { key:'L', create(){}, update(){ ... } }   // OBJECT LITERAL → update runs 30–50×/s → MOVES
  ```
- The exact game pattern (Container subclass + `physics: arcade` + `update(){ ship.x++ }`) **works when expressed as an object-literal scene** — so the gameplay code is sound; only the **scene-as-class** is broken.

**Conclusion:** the playability freeze is a renderer-agnostic lifecycle defect: **class scenes don't step on this CDN build; object-literal scenes do.** The merger must therefore emit scene(s) the runtime can step.

---

## 3. Fix applied in the merger (UNVERIFIED)

Added **Scene-step normalization** inside `GameSystemMerger._bundle_ts_tree`'s boot-hardening block (after the `window.game = new Phaser.Game(config)` capture). It:

1. Locates the config object `var config = { ... }` (also tries `const`/`let`) in the bundled `code`.
2. Finds the `scene: [...]` array **only inside that config block** (scoped — avoids colliding with `scene:` keys in user code like `new Enemy({ scene: this.scene })`).
3. For each class identifier, emits a **subclass** (`class ProsperStepN extends <GameScene>`) whose only addition is:
   ```js
   step(t,d){ if (this.update) this.update.call(this, t, d); }
   ```
4. Replaces `scene: [GameScene]` with `scene: [(subclass-1), ...]`.

**Why a subclass (not an object literal):**
- A **subclass** runs the real constructor → instance fields (`bullets = []`, `score`, `spaceship`, `cursors`) are **preserved**.
- An earlier attempt used an **object-literal wrapper** that copied `preload/create/update` methods; it made `update` run, but the literal lost the instance fields → crashed on `this.bullets.length` (`undefined`). That attempt is dead code; the merger now uses the subclass approach.

**Status:** compiles (`py_compile` OK) but the subclass `step` semantics have **never been browser-tested end to end**. It is a hypothesis about how Phaser's `sys`/`SceneManager` dispatch works, and should be treated as unproven until one live pipeline build is gated green.

---

## 4. What is NOT yet fixed (MUST verify)

- **The subclass-`step` transform's actual runtime behavior.** The concern: Phaser's internal `sys.step` calls `scene.step`, but it may pass state/signals we aren't replicating (`sys.emit('step')`, pre-update timing, physics stepping). The overshadow current block also has a leftover stale `_suffix` var that generated an unused name — clean that up.
- **Whether subclassing `GameScene` presents a *different* class than the one whose `create` adds containers** — we confirmed identity is fine, but re-verify with the subclass.
- **The game's own `update` body** still calls `this.spaceship.move(...)` (exists) and `this.enemyAI.update(time, delta)` (exists) — verified present in bundle. Once stepping is fixed these should animate.
- **`this.physics.add.overlap(this.bullets, ...)` in `create`** — parsed as `bullets` is `[]` at runtime (verified defined), but overlap registered on an initially-empty array may need re-registration; watch for "overlap with empty array" warnings.

---

## 5. Working reference (served, hand-built)

- **URL:** `http://localhost:8090/work/` → `data/serve/star-striker-254b/work/`
- **What it is:** a **manually written** `game.js` that reconstructs the project's own `Spaceship`/`EnemyAI` and registers the scene as an **object literal**. Verified: ship moves on ArrowRight (`400 → 405`), loop steps.
- **This is NOT the pipeline output.** It exists only as a playable control and a structural reference for what the merger must produce (literal-stepped, field-preserving scene).

---

## 6. Other real changes (all in `core/game_system_merger.py`, uncommitted)

Beyond the (unverified) scene-step fix, the working tree carries several **verified-by-construction** hardening additions that predate this session's freeze tracing:

- **Renderer normalization:** `type: Phaser.CANVAS` / `CANSAV` → `Phaser.AUTO` so Container scenes pick WebGL.
- **Physics injection:** if the boot config lacks a `physics:` block, inject `arcade` so `scene.physics.add.existing(...)` doesn't throw.
- **Instance capture:** `new Phaser.Game(config)` → `window.game = new Phaser.Game(config)` (plus a registry-fallback IIFE) so the play gate sees `game:true`.
- **Default-export synthesis** (in `_fix_imports`): JS default-imports of TS modules with only named exports get a synthesized `export default <pick>;`.
- **Stale-root suppression** (in `_ensure_phaser_entrypoint`): a root `index.html` referencing only bare `./main.js` (snake) is regenerated from real gameplay units.

None of these are committed.

---

## 7. Recommendation for next session (resume here)

1. **First prove the subclass-`step` fix in isolation** (cheap, no full pipeline):
   - Take `core/game_system_merger.py`'s generated subclass line and test it in the gold harness (Container + `physics: arcade` + a `step(t,d){ update.call }` subclass). Confirm `update` steps AND `this.bullets` is defined.
2. **Regenerate the full pipeline output** on the 254b units and serve it (mirror `data/serve/star-striker-254b/step/`), then run `scripts/verify-play.cjs` → require **PLAYABLE**.
3. If the subclass works, **clean up** the stale `_suffix` unused-var; commit the merger changes with a clear message.
4. If the subclass does NOT step correctly, the likely fallback is to make the merger emit a scene that is **internally an object literal** but still lives game instance state on itself (e.g. `scene: [{ key, config, create, update }]` where the game builds a real instance). **Do not** hand-ship `/work/` as the deliverable — make the merger produce it.
