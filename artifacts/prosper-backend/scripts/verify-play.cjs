// verify-play.cjs — headless browser "actually plays" verifier for a Prosper game.
//
// Upgrades over the old passive watcher (v1 — boot-only check):
//   1. SENDS REAL INPUT like a normal person. Presses Start (Enter/Space),
//      arrow keys (held + tapped), clicks the canvas — then REQUIRES the game
//      to RESPOND: a scene transition, objects moving, pixels changing, or a
//      score/delta update. A game that boots but never reacts is FROZEN, not
//      playable.
//   2. ADAPTIVE WAIT. Polls every ~400ms for up to maxWaitMs for a scene
//      transition + motion, instead of a fixed sleep.
//   3. MOTION DETECTION. Screenshot region-diffing proves the rendered world
//      changes over time — works even when there is no window.game handle
//      (module-scoped Phaser / Three.js / DOM games).
//   4. ROBUST BOOT DETECTION. Accepts window.Phaser OR a game instance OR
//      canvas-pixel proof the page is rendering.
//   5. EVIDENCE. Emits scenes visited, input sent, FPS estimate, motion ratio,
//      state deltas, console errors, and distinct exit codes.
//
// Exit codes:
//   0  PLAYABLE          — booted, reached a non-boot scene, and RESPONDED to
//                          real input (or demonstrated ongoing motion).
//   2  NO-BOOT           — no canvas / no render at all.
//   3  FROZEN-BOOT       — booted but stuck: no scene transition, no motion
//                          even under active input.
//   4  NO-SCENE-PLAY     — a scene is up and things move, but no DECLARED
//                          gameplay scene from the scene contract was reached.
//   5  HARNESS-FAILED    — the harness itself errored (page crash, etc).
//   6  BLANK-RENDER      — every layer above passed, but no sampled frame
//                          ever contained more than one solid color: nothing
//                          is actually drawn (see canvasEverNonUniform).
//   7  MISSING-ASSETS    — plays, but asset requests 404, sprites render the
//                          __MISSING texture, or none of asset_manifest's
//                          downloaded files are ever loaded.
//
// Usage: BASE=http://127.0.0.1:8010 node verify-play.cjs [maxWaitMs]
// Path-robust (Omarchy migration 2026-09-03): resolve playwright relative to
// this script's backend dir instead of a hardcoded machine path.
const path = require('path');
const BACKEND_DIR = path.resolve(__dirname, '..');
// Prefer the backend's own node_modules; fall back to normal resolution,
// which honours NODE_PATH (service.py points it at `npm root -g`). The
// absolute-path require alone crashed with MODULE_NOT_FOUND on any install
// without a local node_modules, and every build read as "not-playable".
let chromium;
try {
  ({ chromium } = require(BACKEND_DIR + '/node_modules/playwright'));
} catch (_) {
  ({ chromium } = require('playwright'));
}

const BASE = process.env.BASE || 'http://127.0.0.1:8010';
const MAX_WAIT = parseInt(process.argv[2] || '15000', 10); // wait for boot->play
const POLL_MS = 400;
const SCENES_JSON_PATH = process.env.SCENES_JSON || null;
const BACKEND_BASES = (process.env.BACKEND_BASES || '').split(',').filter(Boolean);
const fs = require('fs');

// ── Env loader (reads .env3 from the Prosper parent dir for the vision key) ──
// Never prints key values — only whether the vision path is armed.
function loadEnv3() {
  const candidates = [
    path.resolve(BACKEND_DIR, '..', '.env3'),
    '../.env3',
  ];
  for (const p of candidates) {
    try {
      if (!fs.existsSync(p)) continue;
      const txt = fs.readFileSync(p, 'utf8').replace(/\r\n/g, '\n');
      for (const line of txt.split('\n')) {
        const m = line.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*"?([^"\n]*)"?\s*$/);
        if (m) process.env[m[1]] = m[2];
      }
      return p;
    } catch (_) { /* skip */ }
  }
  return null;
}

console.log(`BASE=${BASE} maxWait=${MAX_WAIT}ms`);
let _pwVersion = '?';
try { _pwVersion = require('playwright/package.json').version; } catch (_) {
  try { _pwVersion = require(BACKEND_DIR + '/node_modules/playwright/package.json').version; } catch (__) {}
}
console.log(`node=${process.version} playwright=${_pwVersion}`);

// ── Scene-graph contract (Task 36/37) ─────────────────────────────────────
let PLAN = null;
if (SCENES_JSON_PATH) {
  try {
    PLAN = JSON.parse(fs.readFileSync(SCENES_JSON_PATH, 'utf8'));
  } catch (e) {
    console.log(`!! scenes.json unreadable (${e.message}) — proceeding without contract`);
  }
}
const planScenes = (PLAN && Array.isArray(PLAN.scenes)) ? PLAN.scenes.map(s => s.key) : null;
const planBoot = (PLAN && PLAN.boot) || null;
console.log(`scenes contract: ${planScenes ? `boot=${planBoot} keys=${planScenes.join(',')}` : 'none'}`);

// ── Helpers ───────────────────────────────────────────────────────────────
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }

// Screenshot-region diff: compares two PNG buffers by sampling bytes.
// v1.txt §2.4: this function was a footgun — it diffs PNG-COMPRESSED bytes
// (DEFLATE streams are not stable across semantically-identical pixels; a
// tiny palette reordering or metadata change produces large diffs and a tiny
// scene mutation can produce near-zero diffs). It is also unused: motion
// detection now uses `canvasHash` sampled in-page via the live canvas's pixel
// data (see L128). Delete the function so it cannot be re-introduced by a
// future contributor as a "quick" comparator. If a true pixel-level PNG
// diff is ever needed, use `sharp` or decode IDAT via zlib + manual chunk
// parsing — do NOT re-add a byte sampler.
function _pixelDiffRatio_removed_v1txt_2_4() { return null; }

// Grab a full-page screenshot as a Buffer.
async function pageShot(page) {
  try {
    return await page.screenshot({ fullPage: true, animations: 'disabled' });
  } catch (_) {
    return null;
  }
}

// ── Phase 2: in-page probe (window.__probe) ────────────────────────────────
// Attached via addInitScript BEFORE the bundle runs so it wraps rAF / input /
// error handlers ahead of the engine. Engine-agnostic: works with or without a
// window.game handle (rAF + canvas hash cover any rAF-driven renderer; Phaser
// `steps` is the bonus path when scenes are observable).
function __probeInitScript() {
  const P = (window.__probe = {
    frames: 0,
    steps: {},          // {sceneKey: count}
    canvasHash: [],     // last ~12 32x32-downsampled hashes (sampled in-rAF)
    // Whether every sample taken so far was a single solid color (a fully
    // blank/black canvas can still trip the existing "did the hash change"
    // liveness check — a scene never renders any geometry but the clear
    // color itself shifts once at boot, e.g. GPU init transients, and that
    // ONE hash delta alone reads as motion). Tracked SEPARATELY from the
    // hash: uniform stays true only if literally every sample was uniform,
    // so one real frame of actual content clears it for good.
    canvasEverNonUniform: false,
    scenes: [],         // [{key, t}]
    inputSeen: { keydown: 0, pointerdown: 0 },
    errors: [],
  });
  const raf = window.requestAnimationFrame.bind(window);
  // §three.js context poisoning: NEVER call getContext() on the game's canvas
  // from the probe. If the engine has not created its GL context yet, our
  // getContext('webgl') call CREATES a webgl1 context and locks the canvas —
  // three.js then requests 'webgl2', gets "Canvas has an existing context of
  // a different type", and retries every frame (game dies, 10+ console
  // errors, hash reader reads a dead context). Instead, passively record the
  // context the GAME creates by wrapping getContext BEFORE the engine runs
  // (init scripts run first), and only readPixels when the engine already
  // holds a context of its own choosing.
  const _origGetContext = HTMLCanvasElement.prototype.getContext;
  const _ctxMap = (window.__probeCtxMap = new WeakMap());
  HTMLCanvasElement.prototype.getContext = function (type, ...rest) {
    const ctx = _origGetContext.call(this, type, ...rest);
    if (ctx && (type === 'webgl' || type === 'webgl2' || type === 'experimental-webgl' || type === '2d')) {
      try { _ctxMap.set(this, ctx); } catch (_) {}
    }
    return ctx;
  };
  // Sample AFTER the engine's frame callback has drawn. Reading before cb()
  // sees a WebGL drawing buffer that was already cleared when the previous
  // frame was composited (preserveDrawingBuffer defaults to false), so every
  // sample of a real, fully drawn Phaser WebGL game came back as one solid
  // color and the gate reported BLANK-RENDER.
  window.requestAnimationFrame = (cb) => raf((t) => {
    P.frames++;
    let ret;
    if (cb) ret = cb(t);
    try {
      const cv = document.querySelector('canvas');
      if (cv && P.canvasHash.length < 12) {
        const r = readCanvasHash(cv); // returns null on failure (skipped, not counted)
        if (r != null) {
          P.canvasHash.push(r.hash);
          if (!r.uniform) P.canvasEverNonUniform = true;
        } else {
          P.canvasHash.push(null);
        }
      }
    } catch (_) {}
    return ret;
  });
  // Canvas hash that works for BOTH 2D and WebGL canvases. A `drawImage(gameCanvas,
  // 0,0,32,32)` into a 2D context yields BLACK (RGB=0) for a WebGL canvas in
  // headless/swiftshader — reading a blank frame makes every hash identical and
  // L-A falsely reports "frozen" (§1.24). So for WebGL we read pixels via the
  // GL context's readPixels (the composite), falling back to a 2D downscale hash
  // for plain 2D canvases. Returns null if nothing readable (skip that sample).
  //
  // ALSO reports `uniform`: whether every sampled byte in this one frame was
  // identical (a solid single color). The existing hash-changed check alone
  // misses a fully blank render — a scene that never draws any geometry can
  // still trip ONE hash delta from a GPU-init transient (the clear color
  // itself settling at boot) and read as "motion" forever after (observed:
  // a build with real game objects at sane positions, camera legitimately
  // pointed at empty space because of an unrelated positioning bug, "playable"
  // per this checker, solid black in an actual browser). `uniform` on the
  // LATEST sample is a direct, cheap read of "is anything actually drawn
  // right now" — no vision/LLM call, just the pixel buffer already in hand.
  function readCanvasHash(cv) {
    try {
      // WebGL: read via the context the GAME itself created (recorded by the
      // getContext wrapper). Never create a context here — see the
      // context-poisoning note above the rAF wrap.
      const gl = (window.__probeCtxMap && window.__probeCtxMap.get(cv));
      if (gl && gl.readPixels) {
        // Round-time readPixels (after present). A single 64x64 corner block
        // (the original hash-only sampling — sufficient for "did THIS corner
        // change over time", useless for "is anything drawn anywhere": most
        // Phaser layouts put HUD/gameplay content away from one WebGL-origin
        // corner, so a solid-black corner reads as blank even with real,
        // visible content elsewhere on screen — caught before commit by
        // testing this against a build with CONFIRMED-by-hand real motion).
        // Sample all four corners + center instead so uniformity reflects
        // the whole canvas, not one arbitrary block of it.
        const w = cv.width, h = cv.height;
        const block = 16;
        const bw = Math.min(block, w), bh = Math.min(block, h);
        const cx = Math.max(0, Math.floor(w / 2) - Math.floor(bw / 2));
        const cy = Math.max(0, Math.floor(h / 2) - Math.floor(bh / 2));
        const origins = [
          [0, 0], [Math.max(0, w - bw), 0],
          [0, Math.max(0, h - bh)], [Math.max(0, w - bw), Math.max(0, h - bh)],
          [cx, cy],
        ];
        const px = new Uint8Array(bw * bh * 4);
        let hash = 0;
        let uniform = true;
        let first = null;
        for (const [ox, oy] of origins) {
          gl.readPixels(ox, oy, bw, bh, gl.RGBA, gl.UNSIGNED_BYTE, px);
          const step = Math.max(1, Math.floor(px.length / 64));
          for (let i = 0; i < px.length; i += step) {
            hash = (hash * 31 + px[i]) >>> 0;
            if (first === null) first = px[i];
            else if (px[i] !== first) uniform = false;
          }
        }
        return { hash: hash >>> 0, uniform };
      }
      // 2D: downscale + getImageData.
      const o = document.createElement('canvas');
      o.width = 32; o.height = 32;
      const ctx = o.getContext('2d');
      ctx.drawImage(cv, 0, 0, 32, 32);
      const d = ctx.getImageData(0, 0, 32, 32).data;
      let h = 0;
      let uniform = true;
      const first = d[0];
      for (let i = 0; i < 256; i += 9) {
        h = (h * 31 + d[i]) >>> 0;
        if (d[i] !== first) uniform = false;
      }
      return { hash: h >>> 0, uniform };
    } catch (_) { return null; }
  }
  // Phaser scene step hook (bonus path when Phaser exists).
  try {
    const stepProto = Phaser && Phaser.Scene && Phaser.Scene.prototype;
    if (stepProto && stepProto.step) {
      const origStep = stepProto.step.bind(stepProto);
      stepProto.step = function (t, d) {
        try { if (this.scene && this.scene.key) P.steps[this.scene.key] = (P.steps[this.scene.key] || 0) + 1; }
        catch (_) {}
        return origStep.call(this, t, d);
      };
    }
  } catch (_) {}
  const hookInput = (type, cap) => window.addEventListener(type, () => { if (P.inputSeen[cap] < 1e6) P.inputSeen[cap]++; }, true);
  hookInput('keydown', 'keydown');
  hookInput('pointerdown', 'pointerdown');
  window.addEventListener('error', (e) => { P.errors.push(String(e.message || e)); });
  window.addEventListener('unhandledrejection', (e) => { P.errors.push(String((e.reason && e.reason.message) || e.reason)); });
}

// Read the in-page probe (never throws). Returns the probe snapshot.
async function probePage(page) {
  try {
    return await page.evaluate(() => {
      const p = window.__probe || {};
      const stepsEntries = Object.entries(p.steps || {});
      // Game-engine scene evidence (independent of the (missing) Phaser .step hook).
      // CDN Phaser 3.60 lacks Scene.prototype.step, so `p.steps` stays empty even for
      // a LIVE scene — read active scenes from the game handle instead (the bonus
      // path the doc allows for window.game). Works when a boot synthesized a game.
      let gameScenes = [];
      try {
        const g = window.game || window.focusGame;
        if (g && g.scene && g.scene.getScenes) {
          gameScenes = g.scene.getScenes(true).map(s => (s.scene && s.scene.key) || '').filter(Boolean);
        }
      } catch (_) {}
      // Combine probe-scenes (from step hooks) + gameScenes when probe has none yet.
      const probeScenes = (p.scenes || []).map(s => s.key);
      const scenes = (probeScenes.length ? probeScenes : gameScenes);
      return {
        frames: p.frames || 0,
        steps: p.steps || {},
        stepScenes: stepsEntries.map(([k]) => k),
        totalSteps: stepsEntries.reduce((a, [, n]) => a + n, 0),
        canvasHash: (p.canvasHash || []).slice(),
        canvasChanges: new Set(p.canvasHash || []).size,
        canvasEverNonUniform: !!p.canvasEverNonUniform,
        scenes,
        gameScenes,
        input: (p.inputSeen || {}).keydown || 0,
        pointers: (p.inputSeen || {}).pointerdown || 0,
        errors: (p.errors || []).slice(),
      };
    });
  } catch (_) { return null; }
}

// Layered verdict (L-A liveness / L-B agency / L-C progress). Returns {layers, pass}.
function evaluateLayers(passive, active, declared) {
  // §1.24 / headless reality: WebGL pixel readback (readPixels AND 2D drawImage of a
  // WebGL canvas) yields BLACK/zero in headless swiftshader, so canvasHash may stay at
  // 1 distinct hash even for a genuinely moving game. L-A must therefore NOT require
  // canvas change as a hard gate — it uses whichever liveness signal the env can read:
  //   - rAF frames advancing (always available), AND
  //   - (canvas changed) OR (a non-boot game scene is active) OR (frames rising with
  //     no JS errors) — so a live-but-unreadable build passes, and a truly frozen one
  //     (dead rAF / only boot scene / JS errors) fails.
  const framesUp = active && passive && active.frames >= 5 && active.frames > passive.frames;
  const canvasMoved = active && active.canvasChanges >= 2;
  const nonBootScene = active && active.scenes.some(k => k && !/boot/i.test(k));
  const noErrors = !(active && active.errors && active.errors.length);
  const liveness = !!(framesUp && (canvasMoved || nonBootScene || noErrors));
  // L-B: agency — real input seen AND the world reacted (scene transition OR an active
  // gameplay scene that advanced, or canvas change beyond passive). Input must be the
  // player's; a live cutscene that ignores input → no agency.
  const activeInput = active && active.input > 0;
  const sceneMoved = !!(active && active.gameScenes.some(k => !/boot/i.test(k)));
  const hashLarger = active && passive && active.canvasChanges > passive.canvasChanges;
  const agency = !!(activeInput && (sceneMoved || hashLarger));
  // L-C: progress — declared gameplay scene reached (best-effort; empty decl = pass-on-a-note).
  let progress = true;
  if (declared && declared.length) {
    const nonBoot = declared.filter(k => !/boot/i.test(k));
    if (nonBoot.length) progress = !!(active && active.scenes.some(k => nonBoot.includes(k)));
  }
  return {
    liveness, agency, progress,
    pass: liveness && agency && progress,
  };
}

// Phase 3: real backend probe. For each declared service base, do an ACTUAL
// HTTP GET /health and record reachability. A multi-service game is only
// "wired" if its backends answer — this replaces the 404-on-static-serve gap.
async function probeBackends(bases) {
  const down = [];
  for (const b of bases) {
    // §5.1 readiness by DISCOVERY, not a hardcoded /health (services differ: some
    // expose /health, others /openapi.json, still others only real routes). Try a
    // short list; any HTTP 2xx/3xx means the service is up and talking.
    const routes = ['/health', '/openapi.json', '/', '/docs'];
    let up = false, lastErr = '';
    for (const r of routes) {
      try {
        const ctrl = new AbortController();
        const t = setTimeout(() => ctrl.abort(), 2500);
        const resp = await fetch(b + r, { signal: ctrl.signal });
        clearTimeout(t);
        if (resp.status < 400) { up = true; break; }
        lastErr = `${r} -> http ${resp.status}`;
      } catch (e) { lastErr = `${r} -> ${e.message || 'unreachable'}`; }
    }
    if (!up) down.push(`${b} ${lastErr}`);
  }
  return { up: bases.length - down.length, total: bases.length, down };
}

// Probe the page for render + scene state + score (best effort, never throws).
async function probeState(page) {
  const state = { canvas: false, phaser: false, game: false, scenes: [], activeLength: 0, hasInput: false };
  try {
    state.canvas = await page.evaluate(() => !!document.querySelector('canvas'));
    state.phaser = await page.evaluate(() => typeof window.Phaser !== 'undefined');
    state.game = await page.evaluate(() => !!(window.game || window.focusGame));
    // Active scenes via the instance, plus best-effort score/lives.
    const g = await page.evaluate(() => {
      const inst = window.game || window.focusGame;
      let scenes = [];
      let score = null, lives = null, paused = null;
      if (inst && inst.scene && inst.scene.getScenes) {
        for (const s of inst.scene.getScenes(true)) {
          const k = s.scene && s.scene.key;
          if (k) scenes.push(k);
          if (score == null && s) {
            try { score = s.score ?? s.points ?? s.scoreText?.text ?? null; } catch (_) { }
            try { lives = s.lives ?? null; } catch (_) { }
            try { paused = s.sys ? s.sys.isPaused() : null; } catch (_) { }
          }
        }
      }
      return { scenes, score, lives, paused };
    });
    state.scenes = g.scenes;
    state.activeLength = g.scenes.length;
    state.score = g.score;
    state.lives = g.lives;
    state.paused = g.paused;
  } catch (_) { /* page might be mid-transition */ }
  return state;
}

// Send a burst of human-like input. Returns a label for evidence.
async function sendProbeInput(page, canvasBounds, probeIdx) {
  const clicks = []; const keys = [];
  const centerX = canvasBounds ? canvasBounds.x + canvasBounds.width / 2 : 450;
  const centerY = canvasBounds ? canvasBounds.y + canvasBounds.height / 2 : 350;
  const actions = [];
  switch (probeIdx % 4) {
    case 0:
      actions.push(['Enter', 120], ['Space', 120], ['ArrowRight', 300], ['ArrowRight', 200], ['ArrowDown', 200]);
      break;
    case 1:
      actions.push(['ArrowUp', 200], ['ArrowLeft', 200], ['Space', 120], ['ArrowRight', 400]);
      break;
    case 2:
      actions.push(['ArrowDown', 300], ['ArrowLeft', 200], ['Enter', 120], ['ArrowUp', 200]);
      break;
    default:
      actions.push(['ArrowRight', 250], ['ArrowDown', 250], ['Enter', 120], ['ArrowRight', 250], ['Space', 120]);
      break;
  }
  for (const [key, holdMs] of actions) {
    try {
      if (holdMs >= 180) {
        await page.keyboard.down(key);
        await sleep(holdMs);
        await page.keyboard.up(key);
      } else {
        await page.keyboard.press(key);
        await sleep(holdMs);
      }
      keys.push(key);
    } catch (_) {}
  }
  try {
    await page.mouse.click(centerX, centerY);
    clicks.push(`${centerX},${centerY}`);
  } catch (_) {}
  return { keys, clicks };
}

// ── Vision probe (multi-provider, key from .env3) ───────────────────────────
// Reads the screenshot and reports text/state evidence a human would see, so the
// verdict is not blind: "START button present", "GAME OVER shown", "score 42",
// etc. Never lets vision-worthiness alone flip a verdict — a vision failure
// degrades to blind liveness instead of a false verdict.
//
// Provider chain (PRIMARY → fallback), last verified 2026-08-13:
//   1. Google Gemini 2.x Flash   (GEMINI_API_KEY)  — PRIMARY. Clean reads on the
//      live play-agent screenshot; `gemini-3.6-flash` returns correct codes.
//      (gemini-2.0-flash / gemini-2.5-flash were 404 "no longer available / to
//      new users" on this key — do NOT pin those.)
//   2. Groq qwen/qwen3.6-27b     (API_KEY_VISION)  — FALLBACK. Works but is a
//      reasoning model (thinking leaks inline) and rate-limits to 429
//      (HTTP 429 / "temporarily unavailable") under load.
//
// NOTE: uses the `https` module (not fetch) because undici's fetch FORBIDS
// overriding User-Agent, and Groq/Cloudflare 1010-blocks non-browser UAs.
const https = require('https');

function httpsPostJson(url, payload, authHeader) {
  return new Promise((resolve) => {
    const body = JSON.stringify(payload);
    const headers = {
      'Content-Type': 'application/json',
      'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
      'Content-Length': Buffer.byteLength(body),
    };
    if (authHeader) headers.Authorization = authHeader;
    const req = https.request(url, { method: 'POST', headers }, (res) => {
      let buf = '';
      res.on('data', (c) => { buf += c; });
      res.on('end', () => resolve({ status: res.statusCode, body: buf }));
    });
    req.on('error', (e) => resolve({ status: 0, body: String(e.message || 'request error') }));
    req.write(body);
    req.end();
  });
}

// Gemini native generateContent call (returns OpenAI-compatible shape).
// `key` must be a bare key — the caller does NOT URL-encode it, so it must not
// contain chars needing escaping (confirmed: AQ.Ab8… worked raw).
function geminiVisionCall(model, messages) {
  const key = process.env.GEMINI_API_KEY;
  if (!key) return Promise.resolve({ status: 0, body: '' });
  const parts = messages.map((m) => m.content).flat();
  return httpsPostJson(
    `https://generativelanguage.googleapis.com/v1beta/models/${model}:generateContent?key=${key}`,
    { contents: [{ parts }], generationConfig: { maxOutputTokens: 256 } }
  );
}

function groqVisionCall(payload) {
  return httpsPostJson('https://api.groq.com/openai/v1/chat/completions', payload, `Bearer ${process.env.API_KEY_VISION}`);
}

async function visionProbe(page, shotBuf) {
  if (!shotBuf) return null;
  const key = process.env.API_KEY_VISION;
  // The .env3 MODEL_VISION (llama-4-maverick) is NOT on this Groq key — models
  // list has no maverick/scout/vision. Verified qwen/qwen3.6-27b accepts image
  // input on this key. But .env3 SHIPS MODEL_VISION=maverick (invalid), so we
  // must NOT trust that env var for the model — hard-default to the verified
  // qwen model and only override via PROSPER_VISION_MODEL.
  const model = process.env.PROSPER_VISION_MODEL || 'qwen/qwen3.6-27b';
  const base64 = shotBuf.toString('base64');
  try {
    // ── 1. PRIMARY: Google Gemini (native generateContent) ──────────────
    if (process.env.GEMINI_API_KEY) {
      const text = await geminiVisionProbe(base64);
      if (text) { console.log(`   [vision] PRIMARY gemini-3.6-flash -> ${JSON.stringify(text)}`); return parseVision(text); }
      console.log('   [vision] gemini returned nothing — falling back to Groq');
    }
    // ── 2. FALLBACK: Groq qwen (may 429 / reasoning-leak) ───────────────
    if (key) {
      const resp = await groqVisionCall({
        model,
        messages: [
          { role: 'system', content: 'You are a game tester reading a game screenshot. Report concisely, one line.' },
          { role: 'user', content: [
            { type: 'text', text: `Reply with ONLY a single code from this list, nothing else: START_BUTTON | CLICK_TO_START | GAME_OVER | SCORE <n> | LEVEL <n> | MENU | LOADING | NO_TEXT. No explanations, no reasoning, no quotes.` },
            { type: 'image_url', image_url: { url: `data:image/png;base64,${base64}` } },
          ] },
        ],
        max_tokens: 24,
        temperature: 0,
      });
      if (resp.status === 200) {
        const text = parseGroqBody(resp.body);
        if (text) { console.log(`   [vision] fallback groq -> ${JSON.stringify(text)}`); return parseVision(text); }
      } else {
        console.log(`   [vision] fallback groq http ${resp.status} — no vision evidence`);
      }
    }
  } catch (e) {
    console.log('   [vision] error:', e.message);
  }
  return null;
}

async function geminiVisionProbe(base64) {
  const model = 'gemini-3.6-flash'; // verified reads the play screenshot. gemini-2.0/2.5 are 404 ("no longer available") on this key — GENERATION endpoint accepts only flash names, so don't pin the old ones.
  const resp = await geminiVisionCall(model, [
    { role: 'user', content: [
      // NOTE: Gemini generateContent text parts use { text: ... } — there is NO
      // `type` field (OpenAI uses {type:'text'}). Including `type` made every
      // vision call 400 ("Unknown name \"type\" at 'contents[0].parts[0]'"),
      // silently disabling the PRIMARY vision provider. Fixed the pipeline.
      { text: `You are a game tester reading a game screenshot. Reply with ONLY a single code from this list, nothing else: START_BUTTON | CLICK_TO_START | GAME_OVER | SCORE <n> | LEVEL <n> | MENU | LOADING | NO_TEXT. No reasoning, no explanations, no quotes.` },
      { inline_data: { mime_type: 'image/png', data: base64 } },
    ] },
  ]);
  if (resp.status !== 200) { console.log(`   [vision] PRIMARY gemini http ${resp.status}`); return ''; }
  try {
    const d = JSON.parse(resp.body);
    // gemini-3.6-flash is a THINKING model — capped output often contains only
    // a thought signature; take any parts[].text and drop the common prefix.
    const text = (d?.candidates?.[0]?.content?.parts || []).map(p => p.text || '').join('').trim();
    return text;
  } catch (_) { return ''; }
}

function parseGroqBody(body) {
  try {
    return (JSON.parse(body)?.choices?.[0]?.message?.content || '').trim();
  } catch (_) { return ''; }
}

// Shared classifier over a single text; handles reasoning-thought leakage by
// taking the LAST known-code match, then returning the tail after it.
function parseVision(text) {
  const norm = (text || '').toUpperCase();
  const codeMatches = [...norm.matchAll(/START_BUTTON|CLICK_TO_START|GAME_OVER|SCORE\s*\d+|LEVEL\s*\d+|MENU|LOADING|NO_TEXT/g)];
  const lastCode = codeMatches.length ? codeMatches[codeMatches.length - 1][0].trim() : '';
  const afterIdx = norm.lastIndexOf(lastCode);
  const tail = afterIdx >= 0 ? (text || '').substring(afterIdx).slice(0, 120) : (text || '').slice(-120);
  return {
    text: (lastCode || tail || '(unclear)').slice(0, 120),
    raw: text,
    start: /START_BUTTON|CLICK_TO_START|PLAY NOW|BEGIN/i.test(lastCode),
    over: /GAME ?OVER/i.test(lastCode),
    score: /SCORE\s*\d+|LEVEL\s*\d+/.test(lastCode),
    scene: /MENU|LEVEL|SCORE|START|CLICK/.test(lastCode),
    moving: /SCORE|LEVEL/.test(lastCode),
  };
}

(async () => {
  const env3 = loadEnv3();
  console.log(`env: said ${env3 ? 'loaded .env3' : 'no .env3'}`);
  console.log(`env: vision ${process.env.GEMINI_API_KEY ? 'gemini+groq ARMED' : (process.env.API_KEY_VISION ? 'groq ARMED' : 'off')}`);
  // The npm `playwright` package pins an exact bundled-Chromium revision and
  // refuses to launch against any other (observed: playwright@1.61.1 wants
  // chromium_headless_shell-1228 while this host only has a pre-baked 1194 —
  // "Executable doesn't exist", HARNESS-FAILED on every single build,
  // regardless of the merged game's actual quality). Rather than triggering a
  // real download (blocked/slow on a locked-down host and unnecessary — any
  // recent Chromium build runs these games fine), prefer an explicit
  // executablePath: a caller-provided override, else a pre-installed browser
  // this host already has, falling back to playwright's own default
  // resolution when neither is present (unmodified behavior elsewhere).
  const fs = require('fs');
  let _chromiumPath = process.env.PLAYWRIGHT_CHROMIUM_PATH || '';
  if (!_chromiumPath) {
    for (const _cand of ['/opt/pw-browsers/chromium']) {
      if (fs.existsSync(_cand)) { _chromiumPath = _cand; break; }
    }
  }
  const _launchOpts = { headless: true, args: ['--no-sandbox', '--enable-webgl', '--enable-webgl2', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] };
  if (_chromiumPath) _launchOpts.executablePath = _chromiumPath;
  const browser = await chromium.launch(_launchOpts);
  const page = await browser.newPage({ viewport: { width: 900, height: 700 } });
  // §3 / Phase 2: attach the in-page probe BEFORE the bundle runs so it wraps
  // rAF + input + error handlers ahead of the engine. (addInitScript is eval'd
  // by the browser on every navigation / worker context.)
  await page.addInitScript(__probeInitScript);
  // Phase 3: expose backend service bases to the app BEFORE it boots, so the
  // frontend's fetch()/API layer can discover real backends instead of guessing
  // a fixed port. The pipeline writes backend.json + BACKEND_BASES; we forward
  // them here. (No key values, just base URLs.)
  if (BACKEND_BASES.length) {
    const bases = BACKEND_BASES;
    await page.addInitScript((bs) => {
      window.__BACKEND_BASES = bs;
      try { window.__PROSPER_CONFIG__ = Object.assign(window.__PROSPER_CONFIG__ || {}, { backendBases: bs }); } catch (_) {}
    }, bases);
  }
  const consoleErrors = [];
  page.on('console', msg => { if (msg.type() === 'error') consoleErrors.push(msg.text()); });
  // Include err.stack, not just err.message: the stack's first frame
  // ("at ... (http://host/main.js:174:22)") is the only way the Python
  // side can attribute a crash to the specific UNIT that caused it —
  // esbuild preserves a "// <tmp-path>/<unit>/<file>" source-boundary
  // comment above each bundled module, so a line number lets the caller
  // walk backward to the nearest one and know which unit to regenerate,
  // instead of failing the whole build with no actionable target.
  page.on('pageerror', err => consoleErrors.push('PAGEERROR: ' + (err.stack || err.message)));
  // Asset layer evidence: which image/audio files the game actually fetched
  // from its OWN tree (not a hotlinked CDN), and which asset requests failed.
  const ASSET_RE = /\.(png|jpe?g|gif|webp|svg|ogg|mp3|wav|m4a)(\?|$)/i;
  const localAssetsOk = new Set(), assetFailures = new Set(), remoteAssets = new Set();
  page.on('response', r => {
    const u = r.url();
    if (!ASSET_RE.test(u)) return;
    const local = u.startsWith(BASE);
    if (r.status() >= 400) assetFailures.add(`${r.status()} ${u.replace(BASE, '')}`);
    else if (local) localAssetsOk.add(u.replace(BASE, ''));
    else remoteAssets.add(u);
  });
  page.on('requestfailed', r => { if (ASSET_RE.test(r.url())) assetFailures.add(`FAILED ${r.url().replace(BASE, '')}`); });

  console.log('1) load game');
  let gotoOk = false;
  try {
    await page.goto(BASE + '/', { waitUntil: 'load', timeout: 25000 });
    gotoOk = true;
  } catch (e) {
    console.error(`!! page.goto failed: ${e.message}`);
  }
  await sleep(600);

  // Boot detection with retry: Phaser/AUTO games may take >600ms to mount the
  // canvas + boot scene. Probe for up to ~3s in-browser (rAF frames rising).
  console.log('2) boot probe (up to 3s)');
  const bootDeadline = Date.now() + 3000;
  while (Date.now() < bootDeadline) {
    const p = await probePage(page);
    if (p && p.frames >= 2 && p.canvasHash.length) break; // rAF ticking + canvas sampled
    await sleep(300);
  }
  const bootProbe = await probePage(page);
  const canvasPresent = bootProbe && bootProbe.canvasHash.length > 0;
  console.log('   render:', JSON.stringify({ frames: bootProbe && bootProbe.frames, hashChanges: bootProbe && bootProbe.canvasChanges, scenes: bootProbe && bootProbe.scenes.slice(0, 6), input: bootProbe && bootProbe.input }));
  if (!canvasPresent) {
    console.error('VERDICT: NO-BOOT (no canvas sampled by probe)');
    console.log('CONSOLE_ERRORS_JSON: ' + JSON.stringify(consoleErrors.slice(0, 10)));
    await browser.close();
    process.exit(2);
  }

  let canvasBounds = null;
  try {
    canvasBounds = await page.evaluate(() => {
      const r = document.querySelector('canvas').getBoundingClientRect();
      return { x: r.left, y: r.top, width: r.width, height: r.height };
    });
  } catch (_) {}

  // ── §3 / Phase 2: passive/active control runs ─────────────────────────────
  // P (passive): ~1.5s, NO input → baseline liveness (kills the attract-mode
  // false-pass: a self-animating background that ignores the player).
  // A (active):   ~2.5s, real input burst → does the world react?
  console.log('3) control runs (passive ~1.5s then active ~2.5s)');
  const PASSIVE_MS = parseInt(process.env.PROBE_PASSIVE_MS || '1500', 10);
  const ACTIVE_MS = parseInt(process.env.PROBE_ACTIVE_MS || '2500', 10);
  let passive = null, active = null;
  // passive window — no input
  const t0 = Date.now();
  while (Date.now() - t0 < PASSIVE_MS) {
    passive = await probePage(page);
    await sleep(250);
  }
  // active window — send input bursts
  let probeIdx = 0;
  const t1 = Date.now();
  while (Date.now() - t1 < ACTIVE_MS) {
    active = await probePage(page);
    const probe = await sendProbeInput(page, canvasBounds, probeIdx++);
    if (probe.keys.length) console.log(`   probe${probeIdx}: sent keys [${probe.keys.join(',')}]`);
    await sleep(POLL_MS);
  }

  const final = await probePage(page);
  // L-B flakiness fix (the 336eda3d three.js "frozen" verdict): `active` is
  // read at the TOP of each loop iteration — BEFORE that iteration's key
  // burst. A burst (sendProbeInput) costs ~1.9s of the 2.5s window, so often
  // only ONE iteration fits and the last read predates every keystroke →
  // active.input=0 → "UNRESPONSIVE" for a game that DID receive input
  // (verified: keydown=5 in-page). Re-read after the loop so the final
  // burst's input evidence is counted. frames still rose, passive/active
  // comparison semantics unchanged.
  if (final) active = final;
  const isBootStub = final && final.scenes.length === 1 && /^boot/i.test(final.scenes[0] || '');
  const hasPhysicsInput = !!(await page.evaluate(() => {
    const g = window.game || window.focusGame;
    if (!g) return false;
    const s = g.scene && g.scene.getScenes(true)[0];
    return !!(s && s.input && (s.input.keyboard || s.input.mouse || s.input.activePointer)) ||
           !!(g.physics && (g.physics.world || g.physics.add));
  }).catch(() => false));

  // ── Layered verdict (L-A liveness / L-B agency / L-C progress) ────────────
  const layers = evaluateLayers(passive, active, planScenes);
  console.log('4) evidence (probe)');
  console.log(`   passive: ${JSON.stringify(passive && { frames: passive.frames, steps: passive.totalSteps, hash: passive.canvasChanges, input: passive.input })}`);
  console.log(`   active:  ${JSON.stringify(active && { frames: active.frames, steps: active.totalSteps, hash: active.canvasChanges, input: active.input, scenes: active.scenes.slice(0, 6) })}`);
  console.log(`   layers:  L_A_liveness=${layers.liveness} L_B_agency=${layers.agency} L_C_progress=${layers.progress}`);
  console.log(`   physicsOrInput=${hasPhysicsInput} bootStub=${isBootStub} errors=${final ? final.errors.length : '?'} visionLog=${0}`);

  // Declared-scene contract: if the plan declares non-boot scenes, one must be active.
  let declaredReached = !planScenes;
  if (planScenes) {
    const nonBootPlan = planScenes.filter(k => k && !/boot/i.test(k));
    const activeScenes = (final && final.scenes) || [];
    declaredReached = nonBootPlan.length === 0
      ? activeScenes.some(k => k && !/boot/i.test(k))
      : activeScenes.some(k => nonBootPlan.includes(k));
    layers.progress = layers.progress && declaredReached;
  }

  // Phase 3: real backend reachability (only when backends were declared).
  let backendStatus = null;
  if (BACKEND_BASES.length) {
    backendStatus = await probeBackends(BACKEND_BASES);
    console.log(`   backends: ${JSON.stringify(backendStatus)}`);
  }

  // VERDICTS (exit codes 0/2/3/4/5) — layered (§3/Phase 2)
  // Emit the machine-readable console-error line BEFORE exiting on any
  // verdict (success or failure) so the Python caller always gets it.
  const emitConsoleErrors = () => console.log('CONSOLE_ERRORS_JSON: ' + JSON.stringify(consoleErrors.slice(0, 10)));
  if (!gotoOk || !canvasPresent) {
    console.error('VERDICT: NO-BOOT — page did not render a canvas.');
    emitConsoleErrors();
    await browser.close();
    process.exit(2);
  }
  if (!active || !passive || active.frames < 2) {
    console.error('VERDICT: NOT-PLAYABLE — probe returned no liveness signal.');
    emitConsoleErrors();
    await browser.close();
    process.exit(3);
  }
  // L-A: a frozen frame (even one that ticks rAF) fails liveness.
  if (!layers.liveness) {
    console.error('VERDICT: NOT-PLAYABLE — FROZEN (L-A liveness failed: loop not advancing + canvas not changing).');
    emitConsoleErrors();
    await browser.close();
    process.exit(3);
  }
  // L-B: draws but ignores the player (attract mode / cutscene) → no agency.
  if (!layers.agency) {
    console.error('VERDICT: NOT-PLAYABLE — UNRESPONSIVE (L-B agency failed: no inputSeen, or world did not react to input beyond passive baseline).');
    emitConsoleErrors();
    await browser.close();
    process.exit(3);
  }
  if (!layers.progress) {
    console.error(`VERDICT: NOT-PLAYABLE — NO_PROGRESS (L-C: declared gameplay scene not reached / fixed, or no state change). planScenes=${planScenes && planScenes.join(',')} active=${(active && active.scenes.join(',')) || ''}`);
    await browser.close();
    process.exit(4);
  }
  // Phase 3 / §5.4: a multi-service game with declared backends is NOT "wired"
  // unless those backends answer real HTTP. If every backend is down, the
  // frontend's API calls would 404 — this is INCONCLUSIVE-as-fail.
  if (BACKEND_BASES.length && backendStatus && backendStatus.up === 0) {
    console.error(`VERDICT: NOT-PLAYABLE — BACKENDS DOWN (multi-service: ${backendStatus.total} declared, ${backendStatus.up} reachable). session not wired.`);
    await browser.close();
    process.exit(4);
  }
  // Every layer above passed — the hash CHANGED, input was seen, a declared
  // scene was reached — yet none of that proves anything actually DREW to
  // the screen. A scene with real game objects at sane positions but an
  // unrelated bug (camera pointed at empty space, sprites never assigned a
  // texture, etc.) still ticks rAF and can even trip one hash delta from a
  // GPU-init transient at boot, passing every check above while a real
  // browser shows solid black the whole time (observed directly this
  // session). canvasEverNonUniform is a direct pixel-content read — cheap,
  // no vision/LLM call — of "was a single non-solid-color frame EVER
  // sampled," across both the passive and active phases combined.
  const everSawContent = (passive && passive.canvasEverNonUniform) || (active && active.canvasEverNonUniform);
  if (!everSawContent) {
    console.error('VERDICT: NOT-PLAYABLE — BLANK-RENDER (every sampled frame was a single solid color; nothing is actually drawn despite passing liveness/agency/progress).');
    emitConsoleErrors();
    await browser.close();
    process.exit(6);
  }
  // ASSET layer: a game that plays but renders Phaser's missing-texture box,
  // 404s its sprites, or ignores the licensed files asset_manifest downloaded
  // (drawing generateTexture rectangles instead) is not shippable. Observed:
  // 4fe5ab0a passed every layer above with 6 __MISSING sprites and art
  // hotlinked from a CDN while its own downloads sat unused.
  let missingTextures = 0;
  try {
    missingTextures = await page.evaluate(() => {
      const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
      if (!g || !g.scene) return 0;
      let n = 0;
      for (const sc of g.scene.getScenes(true)) {
        for (const o of (sc.children && sc.children.list) || []) {
          if (o.texture && o.texture.key === '__MISSING') n++;
        }
      }
      return n;
    });
  } catch (_) {}
  // Physics entities drawn as bare shapes are placeholder art even when every
  // file loaded (a80199bd: the preloader loaded all 27 sprites, the glue drew
  // platforms/gems/enemies as rectangles and circles, and the gate passed).
  let shapeBodies = 0, textureBodies = 0, fallbackBodies = [];
  try {
    [shapeBodies, textureBodies, fallbackBodies] = await page.evaluate(() => {
      const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
      if (!g || !g.scene) return [0, 0, []];
      const SHAPES = ['Rectangle', 'Arc', 'Ellipse', 'Triangle', 'Polygon', 'Star', 'Graphics'];
      let s = 0, t = 0; const fb = [];
      for (const sc of g.scene.getScenes(true)) {
        for (const o of (sc.children && sc.children.list) || []) {
          if (!o.body || !o.visible) continue;
          if (SHAPES.includes(o.type)) s++;
          else if (o.texture && o.texture.key) {
            // A body whose texture is a generated stand-in (a80199bd: the player
            // animated from '__fallback', a 2x2 texture, and was invisible).
            const src = o.texture.getSourceImage && o.texture.getSourceImage();
            const tiny = src && src.width <= 4 && src.height <= 4;
            if (/^__/.test(o.texture.key) || tiny) fb.push(o.texture.key); else t++;
          }
        }
      }
      return [s, t, fb];
    });
  } catch (_) {}
  let downloadedCount = 0;
  try {
    const fs = require('fs'), path = require('path');
    const mf = path.join(process.env.UNITS_DIR || '', 'asset_manifest', 'assets', 'manifest.json');
    if (process.env.UNITS_DIR && fs.existsSync(mf)) {
      const m = JSON.parse(fs.readFileSync(mf, 'utf8'));
      downloadedCount = (m.sourced || []).filter(e => ASSET_RE.test(String(e.local_path || e.path || ''))).length;
    }
  } catch (_) {}
  console.log(`   assets: local_ok=${localAssetsOk.size} remote=${remoteAssets.size} failed=${assetFailures.size} missing_textures=${missingTextures} shape_bodies=${shapeBodies} textured_bodies=${textureBodies} downloaded=${downloadedCount}`);
  const assetProblems = [];
  if (assetFailures.size) assetProblems.push(`asset requests failed: ${[...assetFailures].slice(0, 6).join('; ')}`);
  if (downloadedCount && shapeBodies >= 3 && shapeBodies > textureBodies)
    assetProblems.push(`${shapeBodies} physics entities are drawn as plain shapes (vs ${textureBodies} textured) while ${downloadedCount} sprite files were downloaded (placeholder art)`);
  if (fallbackBodies.length) assetProblems.push(`${fallbackBodies.length} physics entities render a generated fallback texture (${[...new Set(fallbackBodies)].join(', ')}) - invisible stand-in art, e.g. an animation built from a key no asset provides`);
  if (missingTextures) assetProblems.push(`${missingTextures} game objects render the __MISSING texture (texture key never loaded)`);
  if (downloadedCount && !localAssetsOk.size) assetProblems.push(`asset_manifest downloaded ${downloadedCount} files but the game loaded none of them (placeholder graphics)`);
  if (assetProblems.length && process.env.REQUIRE_ASSETS !== '0') {
    console.error(`VERDICT: NOT-PLAYABLE — MISSING-ASSETS (${assetProblems.join(' | ')})`);
    consoleErrors.push(...assetProblems.map(p => 'ASSETS: ' + p));
    emitConsoleErrors();
    await browser.close();
    process.exit(7);
  }
  // A game whose code throws is not playable even when the loop runs and
  // something reacts to input: a80199bd's glue.setup threw on its first
  // physics line (no player, no level) and the gate still said PLAYABLE.
  // Uncaught page errors and the generated wiring's own failure logs
  // ([game] / [systems]) are fatal; the stack attributes them to a unit.
  // Pickup probe: put the camera's follow target on a collectible and require
  // it to be taken. a80199bd rendered five coins nothing was wired to (the glue
  // read a Phaser Group as an array) and every other layer passed.
  try {
    const pick = await page.evaluate(async () => {
      const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
      if (!g || !g.scene) return null;
      const RE = /coin|gem|pickup|collect|star|fruit|jewel/i;
      for (const sc of g.scene.getScenes(true)) {
        const pl = sc.cameras && sc.cameras.main && sc.cameras.main._follow;
        if (!pl || !pl.body || !sc.children) continue;
        const items = sc.children.list.filter(o => o !== pl && o.body && o.active && o.visible
          && o.texture && RE.test(o.texture.key));
        if (!items.length) return null;
        const it = items[0];
        const cx = it.body.center ? it.body.center.x : it.x, cy = it.body.center ? it.body.center.y : it.y;
        for (let i = 0; i < 6; i++) {
          pl.body.reset(cx, cy);
          await new Promise(r => setTimeout(r, 60));
          if (!it.active || !it.visible || !it.scene || !it.body || !it.body.enable) return { ok: true };
        }
        return { ok: false, key: it.texture.key, n: items.length };
      }
      return null;
    });
    console.log(`   pickup: ${pick ? JSON.stringify(pick) : 'n/a'}`);
    if (pick && !pick.ok)
      consoleErrors.push(`[game] pickup broken: the player overlapping a '${pick.key}' (${pick.n} on screen) does not collect it - collectibles are not wired to an overlap`);
  } catch (_) {}
  // Shooter probe (family top_down_action): firing must spawn shots and a
  // shot must destroy an enemy parked in its path. A shooter whose bullets
  // pass through enemies moves, reacts to input and passes every layer above.
  if ((process.env.GAME_FAMILY || '') === 'top_down_action') {
    try {
      const pl = await page.evaluate(() => {
        const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
        for (const sc of (g && g.scene ? g.scene.getScenes(true) : [])) {
          const p = sc.cameras && sc.cameras.main && sc.cameras.main._follow
            || (sc.children && sc.children.list.find(o => o.body && o.texture && /player|ship|hero/i.test(o.texture.key)));
          if (p && p.body) { const cam = sc.cameras.main; return { x: p.x - cam.scrollX, y: p.y - cam.scrollY, w: cam.width, h: cam.height }; }
        }
        return null;
      });
      const shoot = await page.evaluate(async () => {
        const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
        const SHOT = /laser|bullet|shot|projectile|missile|bolt|beam/i;
        const ENEMY = /enemy|alien|ufo|meteor|asteroid|invader|drone|foe/i;
        for (const sc of (g && g.scene ? g.scene.getScenes(true) : [])) {
          if (!sc.children) continue;
          const p = sc.cameras.main._follow
            || sc.children.list.find(o => o.body && o.texture && /player|ship|hero/i.test(o.texture.key));
          if (!p || !p.body) continue;
          const live = () => sc.children.list.filter(o => o.body && o.active && o.visible && o.texture && o !== p);
          const enemies = live().filter(o => ENEMY.test(o.texture.key) && !SHOT.test(o.texture.key));
          window.__probeShots = 0;
          const seen = new Set(live().filter(o => SHOT.test(o.texture.key)));
          const target = enemies[0];
          return { scene: sc.sys.settings.key, enemies: enemies.length, hasTarget: !!target,
                   key: target && target.texture.key, preShots: seen.size };
        }
        return null;
      });
      if (pl && shoot && shoot.hasTarget) {
        const stats = { shots: 0, killed: false };
        const deadline = Date.now() + 3000;
        await page.keyboard.down('Space');
        while (Date.now() < deadline && !stats.killed) {
          const r = await page.evaluate(({ dirs }) => {
            const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
            const sc = g.scene.getScene(dirs.scene);
            const SHOT = /laser|bullet|shot|projectile|missile|bolt|beam/i;
            const ENEMY = /enemy|alien|ufo|meteor|asteroid|invader|drone|foe/i;
            const p = sc.cameras.main._follow
              || sc.children.list.find(o => o.body && o.texture && /player|ship|hero/i.test(o.texture.key));
            window.__probeT = window.__probeT || sc.children.list.find(o => o.body && o.active && o.texture && ENEMY.test(o.texture.key) && !SHOT.test(o.texture.key));
            const t = window.__probeT;
            const shots = sc.children.list.filter(o => o.body && o.active && o.visible && o.texture && SHOT.test(o.texture.key)).length;
            if (!t || !t.active || !t.visible || !t.scene || (t.body && t.body.enable === false))
              return { shots, killed: true };
            // Park the target a short way ahead of the ship, in every axis a
            // shooter might fire along: above for vertical, right for horizontal.
            const ax = window.__probeAxis = ((window.__probeAxis || 0) + 1) % 40;
            const up = ax < 20;
            const x = up ? p.x : p.x + 150, y = up ? p.y - 150 : p.y;
            if (t.body && t.body.reset) t.body.reset(x, y); else t.setPosition(x, y);
            if (t.body && t.body.setVelocity) t.body.setVelocity(0, 0);
            return { shots, killed: false, up };
          }, { dirs: { scene: shoot.scene } });
          stats.shots = Math.max(stats.shots, r.shots);
          stats.killed = r.killed;
          if (!r.killed) {
            // twin-stick games aim at the pointer
            const tx = r.up ? pl.x : pl.x + 150, ty = r.up ? pl.y - 150 : pl.y;
            await page.mouse.move(tx, ty); await page.mouse.down(); await page.waitForTimeout(60); await page.mouse.up();
          }
          await page.waitForTimeout(40);
        }
        await page.keyboard.up('Space');
        // Hit probe: an enemy shot landing on the ship must cost a life or end
        // the run, never silently remove the ship (5b5eb647: CombatSystem's
        // overlap callback took the ship for the projectile and destroyed it,
        // leaving a run with lives left and nothing to fly).
        try {
          const hit = await page.evaluate(async (sceneKey) => {
            const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
            const sc = g.scene.getScene(sceneKey);
            if (!sc || !sc.sys.isActive()) return null;
            const L = sc.children.list;
            const findP = () => L.find(o => o.body && o.active && o.visible && o.texture && /player|ship|hero/i.test(o.texture.key) && !/laser|shield|life|damage/i.test(o.texture.key));
            let p = findP();
            if (!p) {
              // Already gone: allow a death animation, then the run must have ended.
              await new Promise(r => setTimeout(r, 2500));
              const scenes = g.scene.getScenes(true).map(s => s.sys.settings.key);
              return { alive: !!findP(), scenes, already_gone: true };
            }
            const SHOT_RE = /laser_enemy|enemy.*(laser|bullet|shot)|(bullet|shot).*enemy/i;
            let shot = null;
            const FOE = /enemy|alien|ufo|invader|drone|foe/i;
            for (let t = 0; t < 60 && !shot; t++) {  // enemies fire every second or two
              shot = L.find(o => o.body && o.active && o.texture && SHOT_RE.test(o.texture.key));
              if (shot) break;
              // hold the ship within range under the nearest foe so it draws fire
              const foe = L.filter(o => o.body && o.active && o.texture && FOE.test(o.texture.key) && !SHOT_RE.test(o.texture.key))
                .sort((a, b) => Math.abs(a.x - p.x) - Math.abs(b.x - p.x))[0];
              if (foe && p.body && p.body.reset) p.body.reset(foe.x, Math.min(sc.scale.height - 40, foe.y + 200));
              await new Promise(r => setTimeout(r, 100));
            }
            if (!p || !shot) return { skipped: !p ? 'no player' : 'no enemy shot on screen' };
            const key = p.texture.key;
            for (let i = 0; i < 4; i++) {
              if (shot.body && shot.body.reset) shot.body.reset(p.x, p.y); else shot.setPosition(p.x, p.y);
              await new Promise(r => setTimeout(r, 50));
            }
            await new Promise(r => setTimeout(r, 2200));
            const scenes = g.scene.getScenes(true).map(s => s.sys.settings.key);
            const alive = L.some(o => o.active && o.visible && o.texture && o.texture.key === key && o.scene);
            return { alive, scenes };
          }, shoot.scene);
          console.log(`   hit: ${JSON.stringify(hit)}`);
          if (hit && hit.alive === false && hit.scenes.includes(shoot.scene))
            consoleErrors.push(`[game] player vanished: one enemy shot removed the player ship while the run continues (no respawn, no game over) - an overlap callback is treating the ship as the projectile (Phaser passes group-vs-sprite pairs sprite-first)`);
        } catch (e) { console.log(`   hit: probe skipped (${e.message})`); }
        console.log(`   shooter: ${JSON.stringify({ ...shoot, ...stats })}`);
        if (!stats.killed)
          consoleErrors.push(stats.shots
            ? `[game] shooting broken: shots fire but never destroy the '${shoot.key}' enemy parked in their path - projectiles are not wired to an overlap with enemies`
            : `[game] shooting broken: holding Space / clicking fires nothing (no laser/bullet sprite appears) - the fire input is not wired`);
      } else {
        console.log(`   shooter: ${JSON.stringify(shoot)}${pl ? '' : ' (no player found)'}`);
        if (shoot && !shoot.enemies)
          consoleErrors.push(`[game] shooter has no enemies on screen (no enemy/alien/meteor sprite with a body) - waves are not spawning`);
      }
    } catch (e) { console.log(`   shooter: probe skipped (${e.message})`); }
  }
  // Family probes (scripts/probes/<family>.cjs): each drives its family's
  // core loop with real input and fails a game whose loop does nothing.
  {
    const fam = process.env.GAME_FAMILY || '';
    const modPath = path.join(__dirname, 'probes', fam + '.cjs');
    if (fam && fs.existsSync(modPath)) {
      try {
        const r = await require(modPath).probe(page, {
          log: (...a) => console.log(`   ${fam}:`, ...a), sleep });
        console.log(`   ${fam}: ${JSON.stringify(r)}`);
        if (r && !r.ok) consoleErrors.push(`[game] ${fam} core loop broken: ${r.detail}`);
      } catch (e) { console.log(`   ${fam}: probe skipped (${e.message})`); }
    }
  }
  // Scale-up add-ons (conductor/addons): every add-on the pipeline installed
  // must have got its capabilities from the glue, and must pass its own
  // self-test in a live run. Each self-test gets a fresh page: a boss
  // self-test that kills the boss ends the run.
  try {
    const startRun = async (pg) => {
      await pg.goto(BASE + '/', { waitUntil: 'load', timeout: 25000 });
      await pg.waitForTimeout(2500);
      const keys = () => pg.evaluate(() => {
        const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
        return g && g.scene ? g.scene.getScenes(true).map(s => s.sys.settings.key) : [];
      });
      const GAME_RE = /^(game|play|level|world|main_game|gameplay)/i;
      const inGame = ks => ks.some(k => GAME_RE.test(k) && !/over|menu|pause|hud|ui/i.test(k));
      for (const key of ['Enter', 'Space', 'Enter', 'Space']) {
        if (inGame(await keys())) break;
        await pg.keyboard.press(key); await pg.waitForTimeout(900);
      }
      if (!inGame(await keys())) { await pg.mouse.click(450, 350); await pg.waitForTimeout(900); }
      // installAll() runs right after glue.setup resolves
      for (let i = 0; i < 20; i++) {
        const ok = await pg.evaluate(() => !!(window.__prosperAddons && window.__prosperAddons.reports().some(r => r.installed || r.missing.length || r.error)));
        if (ok) break;
        await pg.waitForTimeout(250);
      }
    };
    const ap = await browser.newPage({ viewport: { width: 900, height: 700 } });
    await startRun(ap);
    const ids = await ap.evaluate(() => (window.__prosperAddons && window.__prosperAddons.ids) || []);
    if (ids.length) {
      const reps = await ap.evaluate(() => window.__prosperAddons.reports());
      for (const r of reps) {
        console.log(`   addon ${r.id}: installed=${r.installed}${r.missing.length ? ' missing=' + r.missing.join(',') : ''}${r.error ? ' error=' + r.error.slice(0, 160) : ''} info=${JSON.stringify(r.info || {}).slice(0, 200)}`);
        if (!r.installed)
          consoleErrors.push(`[game] add-on ${r.id} not installed: ${r.missing.length ? 'the glue never called ctx.host.provide({ ' + r.missing.join(', ') + ' })' : r.error}`);
      }
      await ap.close();
      for (const id of ids) {
        if (!reps.find(r => r.id === id && r.installed)) continue;
        const tp = await browser.newPage({ viewport: { width: 900, height: 700 } });
        tp.on('pageerror', e => consoleErrors.push(`PAGEERROR (addon ${id} self-test): ${e.message}`));
        try {
          await startRun(tp);
          const res = await Promise.race([
            tp.evaluate(i => window.__prosperAddons.selfTest(i), id),
            new Promise(r => setTimeout(() => r({ ok: false, detail: 'self-test timed out after 45s' }), 45000)),
          ]);
          // Errors can land after the self-test resolves (a side_view boss
          // self-test left a stomp timer running on the destroyed boss body).
          await tp.waitForTimeout(3000);
          const err = await tp.evaluate(i => { const r = window.__prosperAddons.reports().find(x => x.id === i); return r && r.error; }, id);
          console.log(`   addon ${id}: self-test ${JSON.stringify(res)}${err ? ' runtime error=' + err.slice(0, 160) : ''}`);
          if (!res || !res.ok) consoleErrors.push(`[game] add-on ${id} self-test failed: ${res && res.detail}`);
          if (err) consoleErrors.push(`[game] add-on ${id} threw while running: ${err.slice(0, 300)}`);
        } catch (e) {
          consoleErrors.push(`[game] add-on ${id} self-test could not run: ${e.message}`);
        }
        await tp.close();
      }
    } else {
      await ap.close();
    }
  } catch (e) { console.log(`   addons: check skipped (${e.message})`); }
  // Idle probe: start a fresh run, then touch nothing. A run that ends on its
  // own within seconds is broken (3dbf46ac: the glue polled GoalFlag.reach()
  // every frame, which fires the win, so "LEVEL COMPLETE" came up at once).
  try {
    const idle = await browser.newPage({ viewport: { width: 900, height: 700 } });
    await idle.goto(BASE + '/', { waitUntil: 'load', timeout: 25000 });
    await idle.waitForTimeout(2500);
    const scenesNow = () => idle.evaluate(() => {
      const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
      return g && g.scene ? g.scene.getScenes(true).map(s => s.sys.settings.key) : [];
    });
    const GAME_RE = /^(game|play|level|world|main_game|gameplay)/i;
    const isGame = ks => ks.some(k => GAME_RE.test(k) && !/over|menu|pause|hud|ui/i.test(k));
    for (const key of ['Enter', 'Space']) {
      if (isGame(await scenesNow())) break;
      await idle.keyboard.press(key); await idle.waitForTimeout(900);
    }
    if (!isGame(await scenesNow())) { await idle.mouse.click(450, 350); await idle.waitForTimeout(900); }
    const started = await scenesNow();
    if (isGame(started)) {
      await idle.waitForTimeout(4000);
      const after = await scenesNow();
      console.log(`   idle: started=${started.join(',')} after4s=${after.join(',')}`);
      if (!isGame(after))
        consoleErrors.push(`[game] the run ended by itself within 4s with no input (scenes ${started.join(',')} -> ${after.join(',')}) - a win/lose condition fires on its own`);
    }
    await idle.close();
  } catch (e) { console.log(`   idle: probe skipped (${e.message})`); }
  // A boot-error overlay ("BOOT FAILURE ...") is what a user sees when a second boot call throws on top of a game that is already running
  // (Space Trader a66f77c0): nothing reaches the console as an uncaught error, so the verdict said playable while the screen said failure.
  try {
    const overlay = await page.evaluate(() => {
      const el = document.querySelector('.boot-error, #boot-error, [data-boot-error]');
      const txt = el ? el.innerText : ((document.body && document.body.innerText) || '');
      return (el || /BOOT FAILURE|FATAL ERROR/i.test(txt)) ? txt.replace(/\s+/g, ' ').slice(0, 240) : '';
    });
    if (overlay) consoleErrors.push(`[game] a boot-failure overlay is on screen: ${overlay}`);
  } catch (_) {}
  const fatalErrors = consoleErrors.filter(e => /^PAGEERROR/.test(e) || /^\[(game|systems)\]/.test(e));
  if (fatalErrors.length) {
    console.error(`VERDICT: NOT-PLAYABLE — GAME-ERROR (${fatalErrors.length}): ${fatalErrors[0].slice(0, 300)}`);
    emitConsoleErrors();
    await browser.close();
    process.exit(8);
  }
  console.log(`VERDICT: PLAYABLE — L_A_liveness=${layers.liveness} L_B_agency=${layers.agency} L_C_progress=${layers.progress}; physicsOrInput=${hasPhysicsInput} scenes=${(active && active.scenes.join(','))} errors=${final ? final.errors.length : '?'}${backendStatus ? ` backends=${backendStatus.up}/${backendStatus.total}` : ''}`);

  console.log('5) console errors:', consoleErrors.length ? consoleErrors.slice(0, 8) : 'NONE');
  // Machine-readable console errors (one JSON array on its own line) so the
  // Python caller can lift the EXACT error text + stack into regen evidence
  // and the unit regeneration prompt can fix the root cause (self-repair).
  console.log('CONSOLE_ERRORS_JSON: ' + JSON.stringify(consoleErrors.slice(0, 10)));
  await browser.close();
  console.log('DONE');
  process.exit(0);
})().catch(async (e) => {
  console.error('HARNESS-FAIL', e.message);
  try { const b = process.exit; process.exit(5); } catch (_) {}
});
