// playtest-3d.cjs: play a 3D build the way a person would (a scripted player per genre), at a normal 960x540 window.
//
//   NODE_PATH=$(npm root -g) node playtest-3d.cjs <baseUrl> <outDir> <genre> [seconds]
//
// Unlike verify-3d.cjs (the gate, which only asks "does it react?"), this drives a longer session, takes screenshots on a
// timetable and samples the game's published state and add-on reports, so a human (or a test) can see what actually happened.
// Software rendering is slow, so the number of game seconds that pass in a wall-clock minute is reported too.
// Prints one JSON object on the last stdout line.
const { chromium } = require('playwright');

const BASE = process.argv[2], OUT = process.argv[3], GENRE = process.argv[4] || 'generic', SECS = +(process.argv[5] || 40);
const W = +(process.env.PT_W || 960), H = +(process.env.PT_H || 540);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// what a person would do in each genre, as a function of how long the session has run (seconds) and the page
const PLANS = {
  racing: async (p, t, i) => { await p.keyboard.down('KeyW'); const phase = Math.floor(t / 1.2) % 4; await p.keyboard.up('KeyA'); await p.keyboard.up('KeyD'); if (phase === 1) await p.keyboard.down('KeyA'); if (phase === 3) await p.keyboard.down('KeyD'); if (i % 25 === 12) { await p.keyboard.down('ShiftLeft'); await sleep(200); await p.keyboard.up('ShiftLeft'); } },
  platformer: async (p, t, i) => { await p.keyboard.down('KeyW'); if (i % 3 === 0) { await p.keyboard.down('Space'); await sleep(250); await p.keyboard.up('Space'); } if (i % 7 === 3) { await p.keyboard.up('KeyW'); await p.keyboard.down('KeyD'); await sleep(300); await p.keyboard.up('KeyD'); } },
  dungeon: async (p, t, i) => { const k = ['KeyW', 'KeyD', 'KeyW', 'KeyA'][Math.floor(t / 2) % 4]; for (const o of ['KeyW', 'KeyA', 'KeyD', 'KeyS']) await p.keyboard.up(o); await p.keyboard.down(k); if (i % 2 === 0) { await p.keyboard.press('Space'); } if (i % 11 === 5) await p.keyboard.press('ShiftLeft'); if (i % 9 === 4) await p.keyboard.press('KeyE'); },
  survival: async (p, t, i) => { const k = ['KeyW', 'KeyD', 'KeyS', 'KeyA'][Math.floor(t / 3) % 4]; for (const o of ['KeyW', 'KeyA', 'KeyD', 'KeyS']) await p.keyboard.up(o); await p.keyboard.down(k); if (i === 2) await p.keyboard.press('Digit1'); if (i % 6 === 3) await p.keyboard.press('KeyE'); await p.keyboard.press('Space'); },
  arena: async (p, t, i) => { const k = ['KeyW', 'KeyD', 'KeyS', 'KeyA'][Math.floor(t / 2) % 4]; for (const o of ['KeyW', 'KeyA', 'KeyD', 'KeyS']) await p.keyboard.up(o); await p.keyboard.down(k); await p.mouse.move(W / 2 + Math.sin(t) * 200, H / 2 + Math.cos(t * 1.3) * 80); await p.mouse.down(); await sleep(120); await p.mouse.up(); },
  strategy: async (p, t, i) => { if (i % 4 === 0) await p.keyboard.press('Digit' + (1 + (i / 4) % 4)); const x = W * (0.3 + 0.4 * ((i * 37) % 10) / 10), y = H * (0.35 + 0.3 * ((i * 53) % 10) / 10); await p.mouse.move(x, y); await p.mouse.click(x, y); if (i % 10 === 9) await p.keyboard.press('KeyN'); },
  city: async (p, t, i) => { if (i % 3 === 0) await p.keyboard.press('Digit' + (1 + (i / 3) % 5)); const x = W * (0.25 + 0.5 * ((i * 41) % 10) / 10), y = H * (0.3 + 0.4 * ((i * 59) % 10) / 10); await p.mouse.move(x, y); await p.mouse.click(x, y); },
  generic: async (p, t, i) => { await p.keyboard.down('KeyW'); await sleep(300); },
};

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, ignoreHTTPSErrors: true });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
  page.on('console', (m) => { if (m.type() === 'error' && !/favicon|GPU stall|ReadPixels/.test(m.text())) errors.push(m.text().slice(0, 200)); });
  const state = () => page.evaluate(() => window.__prosper || null).catch(() => null);
  const shots = [];
  const snap = async (name) => { const f = `${OUT}/${name}.png`; await page.screenshot({ path: f }); shots.push(f); };

  await page.goto(BASE + '/index.html');
  await page.waitForFunction(() => window.__prosper && window.__prosper.frames > 12, null, { timeout: 120000 }).catch(() => null);
  await sleep(1500);
  await snap('00_menu');
  await page.keyboard.press('Enter'); await sleep(2500);
  await page.mouse.click(W / 2, H * 0.6).catch(() => null); await sleep(500);
  const first = await state();
  await snap('01_started');

  const plan = PLANS[GENRE] || PLANS.generic;
  const t0 = Date.now(), samples = [];
  let i = 0, shotAt = 6;
  while ((Date.now() - t0) / 1000 < SECS) {
    const t = (Date.now() - t0) / 1000;
    await plan(page, t, i++).catch(() => null);
    await sleep(350);
    if (i % 4 === 0) {
      const s = await state();
      if (s) samples.push({ t: +t.toFixed(1), fps: s.fps, frames: s.frames, scene: s.scene_name, bodies: (s.bodies || []).map((b) => b.p), cam: s.cam, state: s.state, render: s.render });
    }
    if (t >= shotAt) { await snap(String(Math.round(t)).padStart(2, '0') + '_play'); shotAt += SECS / 5; }
  }
  for (const o of ['KeyW', 'KeyA', 'KeyD', 'KeyS', 'Space', 'ShiftLeft']) await page.keyboard.up(o).catch(() => null);
  await snap('99_end');
  const last = await state();
  const addons = await page.evaluate(async () => ({ report: (window.__prosper && window.__prosper.state && window.__prosper.state.addons) || null, tests: window.__prosperAddonTest ? await window.__prosperAddonTest() : null })).catch(() => null);
  // how far did the first body travel, and how many game seconds passed
  const path = samples.map((s) => s.bodies[0]).filter(Boolean);
  let travelled = 0; for (let k = 1; k < path.length; k++) travelled += Math.hypot(path[k][0] - path[k - 1][0], path[k][1] - path[k - 1][1], path[k][2] - path[k - 1][2]);
  const fpsAll = samples.map((s) => s.fps).filter((v) => v != null);
  console.log(JSON.stringify({
    genre: GENRE, wallSeconds: SECS, errors: [...new Set(errors)].slice(0, 10), fpsMin: Math.min(...fpsAll), fpsMax: Math.max(...fpsAll), travelled: +travelled.toFixed(1),
    firstState: first && first.state, lastState: last && last.state, addons, bodies: last && (last.bodies || []).length, render: last && last.render, shots, samples: samples.length,
  }));
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String((e && e.message) || e) })); process.exit(0); });
