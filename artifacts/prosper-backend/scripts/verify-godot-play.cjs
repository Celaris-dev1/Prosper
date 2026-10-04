// verify-godot-play.cjs — headless-browser "does this exported Godot game actually show
// and do anything" probe. Counterpart of verify-play.cjs for Godot Web exports.
//
//   NODE_PATH=$(npm root -g) node verify-godot-play.cjs <baseUrl> <outDir>
//
// Loads <baseUrl>/index.html, takes screenshots while idle and after a fixed input
// script (click, Enter, Space, arrows / WASD), analyses every frame INSIDE the browser
// (no image library needed) and prints one JSON object on the last stdout line:
//   { canvas, frames:[{name,colors,lum}], diffs:[..], console:[..], errors:[..] }
const { chromium } = require('playwright');

const BASE = process.argv[2];
const OUT = process.argv[3];
const BENIGN = /leaked at exit|Pages in use exist at exit|PagedAllocator|Build configuration|favicon|GPU stall|ReadPixels|WebGL: INVALID_OPERATION.*texImage/i;

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(),
    headless: true,
    args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'],
  });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const lines = [];
  page.on('console', (m) => lines.push(m.type() + ': ' + m.text()));
  page.on('pageerror', (e) => lines.push('error: PAGEERROR ' + e.message));

  const analyzer = await browser.newPage();
  // colours (quantised to 4 bits/channel) and a 32x18 luminance grid of a PNG buffer
  const analyse = async (buf) => analyzer.evaluate(async (b64) => {
    const img = new Image();
    img.src = 'data:image/png;base64,' + b64;
    await img.decode();
    const c = document.createElement('canvas');
    c.width = 128; c.height = 72;
    const x = c.getContext('2d');
    x.drawImage(img, 0, 0, 128, 72);
    const d = x.getImageData(0, 0, 128, 72).data;
    const seen = new Set();
    const grid = new Array(32 * 18).fill(0);
    for (let py = 0; py < 72; py++) {
      for (let px = 0; px < 128; px++) {
        const i = (py * 128 + px) * 4;
        seen.add(((d[i] >> 4) << 8) | ((d[i + 1] >> 4) << 4) | (d[i + 2] >> 4));
        const lum = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];
        grid[Math.floor(py / 4) * 32 + Math.floor(px / 4)] += lum / 16;
      }
    }
    return { colors: seen.size, grid };
  }, buf.toString('base64'));

  const frames = [];
  const grids = [];
  const snap = async (name) => {
    const buf = await page.screenshot({ path: `${OUT}/${name}.png` });
    const a = await analyse(buf);
    frames.push({ name, colors: a.colors });
    grids.push(a.grid);
  };

  await page.goto(BASE + '/index.html');
  // the wasm engine is ~40 MB: wait for the canvas, then give the game time to boot
  await page.waitForSelector('canvas', { timeout: 30000 }).catch(() => {});
  const canvas = await page.evaluate(() => {
    const c = document.querySelector('canvas');
    return c ? { w: c.width, h: c.height } : null;
  });
  await page.waitForTimeout(9000);
  await snap('f1_idle');
  await page.waitForTimeout(1500);
  await snap('f2_idle');

  // ---- start the game: a title screen that never advances is not a playable game ----
  // Try, in order: Tab+Enter (focus the first button, press it), Enter, Space, then clicks down the
  // middle of the screen where a Play button usually is. Stop at the first attempt that changes the
  // picture a lot compared with the first frame (mean luminance change over the 32x18 grid).
  const gridDiff = (a, b) => { let t = 0; for (let k = 0; k < a.length; k++) t += Math.abs(a[k] - b[k]); return t / a.length; };
  const START_MIN = 1.5;
  const LIVE_MIN = 0.6;                       // a menu-less game animates on its own
  const idleDiff = gridDiff(grids[0], grids[1]);
  const live = idleDiff >= LIVE_MIN;
  const attempts = [
    ['enter', async () => { await page.keyboard.press('Enter'); }],
    ['space', async () => { await page.keyboard.press('Space'); }],
    ['click_395', async () => { await page.mouse.click(640, 395); }],
    ['click_360', async () => { await page.mouse.click(640, 360); }],
    ['click_430', async () => { await page.mouse.click(640, 430); }],
    ['click_470', async () => { await page.mouse.click(640, 470); }],
    ['click_520', async () => { await page.mouse.click(640, 520); }],
    ['tab_enter', async () => { await page.keyboard.press('Tab'); await page.keyboard.press('Enter'); }],
  ];
  const tried = [];
  let startedBy = null;
  for (const [name, act] of (live ? [] : attempts)) {
    await act();
    await page.waitForTimeout(1300);
    await snap('s_' + name);
    const d = gridDiff(grids[0], grids[grids.length - 1]);
    tried.push({ name, diff: +d.toFixed(3) });
    if (d >= START_MIN) { startedBy = name; break; }
  }
  const idxAfterStart = grids.length;

  if (startedBy || live) {
    await page.keyboard.down('ArrowRight');
    await page.keyboard.down('d');
    await page.keyboard.press('Space');
    await page.waitForTimeout(1200);
    await snap('g1_moving_right');
    await page.keyboard.up('ArrowRight');
    await page.keyboard.up('d');
    await page.keyboard.down('ArrowLeft');
    await page.keyboard.down('a');
    await page.keyboard.press('ArrowUp');
    await page.waitForTimeout(1200);
    await snap('g2_moving_left');
    await page.keyboard.up('ArrowLeft');
    await page.keyboard.up('a');
  }

  const diffs = [];
  for (let i = Math.max(1, idxAfterStart - 1); i < grids.length; i++) diffs.push(+gridDiff(grids[i - 1], grids[i]).toFixed(3));
  // each engine error is printed twice (message, then an "at: file:line" line): keep the message
  const errors = [...new Set(lines
    .filter((l) => /^(error|assert)/i.test(l) || /SCRIPT ERROR|Parse Error|Node not found|Invalid (get|call|access)/.test(l))
    .filter((l) => !BENIGN.test(l))
    .filter((l) => !/^error:\s+at:/i.test(l))
    .map((l) => l.replace(/^error:\s*/i, '')))];
  console.log(JSON.stringify({ canvas, frames, diffs, started: !!startedBy, startedBy, tried, idleDiff: +idleDiff.toFixed(3), live, console: lines.slice(0, 60), errors: errors.slice(0, 25) }));
  await browser.close();
})().catch((e) => {
  console.log(JSON.stringify({ fatal: String(e && e.message || e), canvas: null, frames: [], diffs: [], console: [], errors: [] }));
  process.exit(0);
});
