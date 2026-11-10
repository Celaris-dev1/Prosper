// verify-3d.cjs — state-based play probe for 3D web games (exported Godot or three.js).
//
//   NODE_PATH=$(npm root -g) node verify-3d.cjs <baseUrl> <outDir>
//
// Software rendering makes a 3D game run at a few frames per second, so this probe never judges by
// elapsed time or by how much the picture changed. It reads window.__prosper (written by the
// pipeline-owned ProsperProbe autoload: scene, bodies, camera, game state) and waits until the
// state changes or a generous timeout passes. It runs a small viewport with the default rendering
// path. Prints one JSON object on the last stdout line.
const { chromium } = require('playwright');

const BASE = process.argv[2];
const OUT = process.argv[3];
const W = +(process.env.G3D_W || 480), H = +(process.env.G3D_H || 270);
const BENIGN = /leaked at exit|Pages in use exist at exit|PagedAllocator|Build configuration|favicon|GPU stall|ReadPixels|WebGL: INVALID_OPERATION.*texImage/i;
const EPS = 0.05;

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(),
    headless: true,
    args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  // The gate's browser is a throwaway: behind a TLS-inspecting proxy it cannot verify the CDN that serves three.js,
  // so HTTPS errors are ignored here (the page holds no secrets).
  const context = await browser.newContext({ viewport: { width: W, height: H }, ignoreHTTPSErrors: true });
  const page = await context.newPage();
  const lines = [];
  // "Failed to load resource: 404" names nothing on its own; append the file so a missing favicon (benign) can be told from a missing asset
  page.on('console', (m) => lines.push(m.type() + ': ' + m.text() + (/^Failed to load resource/.test(m.text()) && m.location() && m.location().url ? ' ' + m.location().url : '')));
  // the first stack frames ride on the same line: the pipeline maps `main.js:LINE:COL` back to the unit that threw (without them it
  // fell back to the type checker's owner and regenerated the wrong unit: Harbour Heist h01, updateLighting called with one argument)
  page.on('pageerror', (e) => lines.push('error: PAGEERROR ' + e.message + ((e.stack || '').split('\n').slice(1, 6).map((l) => ' | ' + l.trim()).join(''))));
  const analyzer = await browser.newPage();
  const colours = async (buf) => analyzer.evaluate(async (b64) => {
    const img = new Image(); img.src = 'data:image/png;base64,' + b64; await img.decode();
    const c = document.createElement('canvas'); c.width = 96; c.height = 54;
    const x = c.getContext('2d'); x.drawImage(img, 0, 0, 96, 54);
    const d = x.getImageData(0, 0, 96, 54).data; const seen = new Set();
    for (let i = 0; i < d.length; i += 4) seen.add(((d[i] >> 4) << 8) | ((d[i + 1] >> 4) << 4) | (d[i + 2] >> 4));
    // a coarse look signature: mean luminance on a 16x9 grid (each cell is 6x6 pixels of the 96x54 copy), for the screenshot baseline
    const sig = [];
    for (let gy = 0; gy < 9; gy++) for (let gx = 0; gx < 16; gx++) { let sum = 0; for (let yy = 0; yy < 6; yy++) for (let xx = 0; xx < 6; xx++) { const k = ((gy * 6 + yy) * 96 + gx * 6 + xx) * 4; sum += 0.2126 * d[k] + 0.7152 * d[k + 1] + 0.0722 * d[k + 2]; } sig.push(Math.round(sum / 36)); }
    return { n: seen.size, sig };
  }, buf.toString('base64'));
  const shots = [];
  const snap = async (name) => { const buf = await page.screenshot({ path: `${OUT}/${name}.png` }); const c = await colours(buf); shots.push({ name, colors: c.n, sig: c.sig }); };
  const state = () => page.evaluate(() => window.__prosper || null).catch(() => null);

  const dist = (a, b) => Math.hypot(...a.map((v, i) => v - (b[i] || 0)));
  const bodyMap = (s) => Object.fromEntries(((s && s.bodies) || []).map((b) => [b.n, b.p]));
  // how much changed between two reports: body movement, camera movement, scene change
  const delta = (a, b) => {
    if (!a || !b) return { moved: 0, cam: 0, scene: false, bodies: 0 };
    const ma = bodyMap(a), mb = bodyMap(b); let moved = 0;
    for (const k of Object.keys(mb)) if (ma[k]) moved = Math.max(moved, dist(ma[k], mb[k]));
    const cam = a.cam.length && b.cam.length ? dist(a.cam, b.cam) : 0;
    const ui = a.ui !== undefined && b.ui !== undefined && a.ui !== b.ui;   // a DOM menu/overlay appeared or went away
    return { moved, cam, scene: a.scene_name !== b.scene_name || a.scene !== b.scene || ui,
             bodies: Object.keys(mb).length - Object.keys(ma).length };
  };
  const changed = (d) => d.moved > EPS || d.cam > EPS || d.scene || d.bodies !== 0;
  const waitChange = async (from, ms) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) {
      await page.waitForTimeout(400);
      const s = await state();
      if (s && changed(delta(from, s))) return s;
    }
    return null;
  };

  await page.goto(BASE + '/index.html');
  let s0 = null;
  try {
    await page.waitForFunction(() => window.__prosper && window.__prosper.frames > 12, null, { timeout: 120000 });
    s0 = await state();
  } catch (e) { /* hook never appeared */ }
  const out = { hook: !!s0, console: lines.slice(0, 60) };
  if (!s0) {
    await snap('f0_nohook');
    out.frames = shots;
    out.errors = pickErrors(lines);
    console.log(JSON.stringify(out)); await browser.close(); return;
  }
  await snap('f1_boot');
  out.scene0 = s0.scene_name;
  out.fps = [s0.fps];

  // a game that animates on its own (idle) has something live even before the menu is passed
  await page.waitForTimeout(2500);
  const sIdle = await state();
  const idle = delta(s0, sIdle);
  out.idle = { moved: +idle.moved.toFixed(3), cam: +idle.cam.toFixed(3) };
  out.live = idle.moved > EPS || idle.cam > EPS;

  // ---- start: Enter, Space, click the middle, click lower; success = the world changed ----
  const attempts = [
    ['enter', async () => { await page.keyboard.press('Enter'); }],
    ['space', async () => { await page.keyboard.press('Space'); }],
    ['click_mid', async () => { await page.mouse.click(W / 2, H * 0.55); }],
    ['click_low', async () => { await page.mouse.click(W / 2, H * 0.72); }],
    ['tab_enter', async () => { await page.keyboard.press('Tab'); await page.keyboard.press('Enter'); }],
  ];
  let cur = sIdle || s0, startedBy = null;
  const hasBodies = (s) => ((s && s.bodies) || []).length > 0;
  // Bodies already moving on their own mean the game is running. Otherwise always try to start it:
  // a menu can sit on top of a scene that already holds a body. If nothing reacts but a body exists,
  // treat the world as already running and go on to the input test.
  const running = hasBodies(cur) && idle.moved > EPS;
  // A start-like button on screen (Play, Deploy, ...) is a menu: it must go away after a start input.
  // Bodies that move on their own under a menu (idle drones) do not mean the game was started
  // (G7 a47df081 passed with the Deploy menu still on screen after every input).
  const START_BTN = /\b(play|start|deploy|begin|launch|new game|continue)\b/i;
  const menuUp = START_BTN.test((cur && cur.buttons) || '');
  const menuGone = (st) => !!st && !START_BTN.test(st.buttons || '');
  const waitMenu = async (ms) => {
    const t0 = Date.now();
    while (Date.now() - t0 < ms) {
      await page.waitForTimeout(400);
      const st = await state();
      if (menuGone(st)) return st;
    }
    return null;
  };
  out.menu0 = (cur && cur.buttons) || '';
  if (running && !menuUp) startedBy = 'already-running';
  else {
    for (const [name, act] of attempts) {
      await act();
      const after = menuUp ? await waitMenu(3000) : await waitChange(cur, hasBodies(cur) ? 3000 : 6000);
      await snap('s_' + name);
      if (after) { startedBy = name; cur = after; break; }
    }
    if (!startedBy && hasBodies(cur) && !menuUp) startedBy = 'world-present';
  }
  out.menuStuck = menuUp && !startedBy;
  out.startedBy = startedBy;
  out.started = (!!startedBy || out.live) && !out.menuStuck;
  out.scene1 = cur.scene_name;

  // ---- respond: drive with input and wait for any body or the camera to move ----
  if (out.started) {
    await page.waitForTimeout(1500);
    const base = await state();
    const before = await state();
    const keys = [['KeyW', 'w'], ['KeyD', 'd'], ['Space', 'space'], ['ArrowUp', 'up']];
    let best = { moved: 0, cam: 0 }, movedBy = null;
    for (const [code, name] of keys) {
      const a = await state();
      await page.keyboard.down(code);
      const after = await waitChange(a, 5000);
      await page.keyboard.up(code);
      const d = delta(a, after || await state());
      if (d.moved > best.moved || d.cam > best.cam) { best = d; movedBy = name; }
      if (after && (d.moved > EPS || d.cam > EPS)) break;
    }
    // mouse look
    if (!movedBy) {
      const a = await state();
      await page.mouse.move(W / 2, H / 2); await page.mouse.down(); await page.mouse.move(W / 2 + 120, H / 2 - 20, { steps: 6 }); await page.mouse.up();
      const after = await waitChange(a, 4000);
      const d = delta(a, after || await state());
      if (d.cam > EPS) { best = d; movedBy = 'mouse_look'; }
    }
    await snap('g1_after_input');
    const last = await state();
    out.responded = !!movedBy;
    out.movedBy = movedBy;
    out.response = { moved: +best.moved.toFixed(3), cam: +best.cam.toFixed(3) };
    out.bodies = ((last && last.bodies) || []).length;
    out.gameState = last && last.state;
    out.fps = [s0.fps, last && last.fps].filter((v) => v != null);
    out.uid = last && last.uid; out.peers = last && last.peers;
  }
  // add-ons: what the build installed, their live numbers, and their own self-tests (the page exposes window.__prosperAddonTest)
  // the model shop's models (conductor/model_shop): which exist and which the game asked for
  out.models = await page.evaluate(() => { const m = globalThis.ProsperModels; try { return m && m.list ? { list: m.list().map((x) => ({ name: x.name, role: x.role })), used: m.used ? m.used() : null } : null; } catch (e) { return null; } }).catch(() => null);
  out.addons = await page.evaluate(async () => ({
    report: (window.__prosper && window.__prosper.state && window.__prosper.state.addons) || null,
    tests: window.__prosperAddonTest ? await window.__prosperAddonTest() : null,
  })).catch((e) => ({ error: String((e && e.message) || e) }));
  const fin = await state(); out.render = (fin && fin.render) || null;
  out.frames = shots;
  out.errors = pickErrors(lines);
  // A boot-failure overlay is what the player sees when a second boot call throws on top of a game that already runs (Space Trader a66f77c0:
  // `boot()` appended with no arguments -> "Cannot read properties of undefined (reading 'container')"). Nothing reaches the console as an
  // uncaught error, so the probe saw a healthy game while the screen said BOOT FAILURE.
  try {
    const overlay = await page.evaluate(() => {
      const el = document.querySelector('.boot-error, #boot-error, [data-boot-error]');
      const txt = el ? el.innerText : ((document.body && document.body.innerText) || '');
      return (el || /BOOT FAILURE|FATAL ERROR/i.test(txt)) ? txt.replace(/\s+/g, ' ').slice(0, 240) : '';
    });
    if (overlay) out.errors.push('boot-failure overlay on screen: ' + overlay);
  } catch (_) {}
  out.console = lines.slice(0, 40).concat(lines.length > 40 ? ['... ' + (lines.length - 80 > 0 ? lines.length - 80 : 0) + ' lines skipped ...'] : [], lines.slice(40).slice(-40));  // boot AND the input phase
  console.log(JSON.stringify(out));
  await browser.close();

  function pickErrors(ls) {
    return [...new Set(ls
      .filter((l) => /^(error|assert)/i.test(l) || /SCRIPT ERROR|Parse Error|Node not found|Invalid (get|call|access)/.test(l))
      .filter((l) => !BENIGN.test(l))
      .filter((l) => !/^error:\s+at:/i.test(l))
      .map((l) => l.replace(/^error:\s*/i, '')))].slice(0, 25);
  }
})().catch((e) => {
  console.log(JSON.stringify({ fatal: String(e && e.message || e), hook: false, frames: [], errors: [], console: [] }));
  process.exit(0);
});
