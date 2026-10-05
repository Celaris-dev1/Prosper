#!/usr/bin/env node
// Capture evidence frames from a served browser game for the judges (conductor/judging).
// Usage: BASE=http://127.0.0.1:PORT OUT=/dir node capture-frames.cjs
// Prints one JSON line: {frames:[{name,path}], console_errors:[], page_errors:[], canvas:{w,h}, scene_keys:[], states:[]}
// A frame that could not be taken is simply absent; the caller treats missing evidence as unmeasured.
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');

const BASE = process.env.BASE;
const OUT = process.env.OUT;
const WAIT_MS = parseInt(process.env.BOOT_MS || '3000', 10);
if (!BASE || !OUT) { console.error('BASE and OUT required'); process.exit(5); }
fs.mkdirSync(OUT, { recursive: true });

const START_KEYS = ['Enter', 'Space'];
const MOVES = [['ArrowRight', 500], ['ArrowLeft', 300], ['ArrowUp', 250], ['Space', 120], ['KeyD', 400], ['KeyA', 300], ['KeyW', 250]];

(async () => {
  const result = { frames: [], console_errors: [], page_errors: [], canvas: null, scene_keys: [], states: [] };
  let browser;
  try {
    // Same browser resolution as verify-play.cjs: an explicit override, else the pre-installed Chromium.
    let exe = process.env.PLAYWRIGHT_CHROMIUM_PATH || '';
    if (!exe && fs.existsSync('/opt/pw-browsers/chromium')) exe = '/opt/pw-browsers/chromium';
    const opts = { headless: true, args: ['--no-sandbox', '--enable-webgl', '--enable-webgl2', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] };
    if (exe) opts.executablePath = exe;
    browser = await chromium.launch(opts);
    const page = await browser.newPage({ viewport: { width: 960, height: 640 } });
    page.on('console', m => { if (m.type() === 'error') result.console_errors.push(m.text().slice(0, 300)); });
    page.on('pageerror', e => result.page_errors.push(String(e.message || e).slice(0, 300)));
    await page.goto(BASE + '/index.html', { waitUntil: 'load', timeout: 20000 });
    await page.waitForTimeout(WAIT_MS);

    const shot = async (name) => {
      const p = path.join(OUT, name + '.png');
      try { await page.screenshot({ path: p, animations: 'disabled' }); result.frames.push({ name, path: p }); } catch (_) { /* unmeasured */ }
    };
    const snap = async () => page.evaluate(() => {
      const g = window.game || (window.Phaser && window.Phaser.GAMES && window.Phaser.GAMES[0]);
      const keys = g && g.scene ? g.scene.getScenes(true).map(s => s.scene.key) : [];
      const c = document.querySelector('canvas');
      return { active_scenes: keys, canvas: c ? { w: c.width, h: c.height } : null, text: (document.body.innerText || '').slice(0, 200) };
    }).catch(() => null);

    await shot('01_boot');
    const s0 = await snap(); if (s0) { result.states.push(s0); result.canvas = s0.canvas; }

    // Get past a title screen the way a player would: click the middle, then the usual start keys.
    const box = await page.evaluate(() => { const c = document.querySelector('canvas'); if (!c) return null; const r = c.getBoundingClientRect(); return { x: r.x, y: r.y, w: r.width, h: r.height }; }).catch(() => null);
    if (box) {
      for (const [fx, fy] of [[0.5, 0.55], [0.5, 0.7], [0.5, 0.5]]) {
        await page.mouse.click(box.x + box.w * fx, box.y + box.h * fy).catch(() => {});
        await page.waitForTimeout(500);
      }
    }
    for (const k of START_KEYS) { await page.keyboard.press(k).catch(() => {}); await page.waitForTimeout(400); }
    await page.waitForTimeout(1200);
    await shot('02_after_start');
    const s1 = await snap(); if (s1) result.states.push(s1);

    // Play: the family's own script (CAPTURE_SCRIPT, JSON actions in fractions of the canvas) so two builds of
    // one kind are driven by the same inputs; a generic burst of common controls when none is given.
    const script = (() => { try { const v = JSON.parse(process.env.CAPTURE_SCRIPT || 'null'); return Array.isArray(v) ? v : null; } catch (_) { return null; } })();
    const at = (fx, fy) => box ? [box.x + box.w * fx, box.y + box.h * fy] : [480 * fx * 2, 320 * fy * 2];
    const run = async (a) => {
      try {
        if (a.type === 'hold') {
          for (const k of a.keys || []) await page.keyboard.down(k);
          await page.waitForTimeout(a.ms || 400);
          for (const k of a.keys || []) await page.keyboard.up(k);
        } else if (a.type === 'tap') {
          for (const k of a.keys || []) { await page.keyboard.press(k); }
        } else if (a.type === 'click') {
          const [x, y] = at(a.x ?? 0.5, a.y ?? 0.5); await page.mouse.click(x, y);
        } else if (a.type === 'move') {
          const [x, y] = at(a.x ?? 0.5, a.y ?? 0.5); await page.mouse.move(x, y, { steps: 6 });
        } else if (a.type === 'drag') {
          const [fx, fy] = at(a.fromX ?? 0.4, a.fromY ?? 0.5); const [x, y] = at(a.x ?? 0.6, a.y ?? 0.5);
          await page.mouse.move(fx, fy); await page.mouse.down(); await page.mouse.move(x, y, { steps: 10 }); await page.mouse.up();
        } else if (a.type === 'wait') {
          await page.waitForTimeout(Math.min(a.ms || 100, 2000));
        }
      } catch (_) { /* a control that cannot be driven is simply skipped */ }
    };
    for (let round = 0; round < 3; round++) {
      if (script) {
        for (const a of script.slice(0, 24)) await run(a);
      } else {
        for (const [k, ms] of MOVES) { await run({ type: 'hold', keys: [k], ms }); }
        await run({ type: 'move', x: 0.2 + 0.3 * round, y: 0.6 });
        await run({ type: 'click', x: 0.3 + 0.2 * round, y: 0.5 });
      }
      await page.waitForTimeout(700);
      if (round === 0) await shot('03_play_early');
      if (round === 2) await shot('04_play_late');
    }
    const s2 = await snap(); if (s2) result.states.push(s2);
    result.scene_keys = (s2 && s2.active_scenes) || [];
  } catch (e) {
    result.error = String(e.message || e).slice(0, 300);
  } finally {
    if (browser) await browser.close().catch(() => {});
  }
  console.log(JSON.stringify(result));
})();
