// polish-3d.cjs: measurable polish checks for a 3D build at several screen sizes, with touch emulation on the phone sizes.
//
//   NODE_PATH=$(npm root -g) node polish-3d.cjs <baseUrl> <outDir>
//
// For each viewport it loads the page fresh and reports: time to the first frames, whether a tap/click starts the game,
// whether the phone sizes show touch controls, which text elements are cut off by the screen edge, which overlap each other,
// and the smallest readable text size. Prints one JSON object on the last stdout line.
const { chromium } = require('playwright');

const BASE = process.argv[2], OUT = process.argv[3];
const VIEWS = [
  { name: 'desktop', w: 1280, h: 720, touch: false },
  { name: 'laptop', w: 800, h: 600, touch: false },
  { name: 'phone_landscape', w: 844, h: 390, touch: true },
  { name: 'phone_portrait', w: 390, h: 844, touch: true },
];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// runs in the page: every visible text element with its box, then edge cuts, overlaps and the smallest font
function measure() {
  const vw = innerWidth, vh = innerHeight, items = [];
  const touchRoot = [...document.querySelectorAll('*')].filter((e) => getComputedStyle(e).touchAction === 'none' && getComputedStyle(e).position === 'fixed');
  for (const e of document.querySelectorAll('body *')) {
    if (e.tagName === 'CANVAS' || e.tagName === 'SCRIPT' || e.tagName === 'STYLE') continue;
    const cs = getComputedStyle(e);
    if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    const own = [...e.childNodes].filter((n) => n.nodeType === 3).map((n) => n.textContent.trim()).join(' ').trim();
    if (!own) continue;
    const r = e.getBoundingClientRect();
    if (r.width < 2 || r.height < 2) continue;
    if (touchRoot.some((t) => t.contains(e))) continue;                       // the virtual pad is checked on its own
    items.push({ text: own.slice(0, 28), x: r.left, y: r.top, r: r.right, b: r.bottom, font: parseFloat(cs.fontSize) || 0, el: e });
  }
  const cut = items.filter((i) => i.x < -1 || i.y < -1 || i.r > vw + 1 || i.b > vh + 1).map((i) => `${i.text} (${Math.round(i.x)},${Math.round(i.y)})-(${Math.round(i.r)},${Math.round(i.b)})`);
  const overlaps = [];
  for (let a = 0; a < items.length; a++) for (let b = a + 1; b < items.length; b++) {
    const A = items[a], B = items[b];
    if (A.el.contains(B.el) || B.el.contains(A.el)) continue;
    const w = Math.min(A.r, B.r) - Math.max(A.x, B.x), h = Math.min(A.b, B.b) - Math.max(A.y, B.y);
    if (w > 4 && h > 4 && (w * h) / Math.min((A.r - A.x) * (A.b - A.y), (B.r - B.x) * (B.b - B.y)) > 0.25) overlaps.push(`${A.text} x ${B.text}`);
  }
  const pad = [...document.querySelectorAll('*')].filter((e) => getComputedStyle(e).touchAction === 'none' && getComputedStyle(e).position === 'fixed');
  const buttons = pad.flatMap((p) => [...p.children].filter((b) => { const cs = getComputedStyle(b); const r = b.getBoundingClientRect(); return cs.display !== 'none' && r.width > 0; }));   // the stick and the action buttons (not the stick's nub)
  const small = buttons.filter((b) => { const r = b.getBoundingClientRect(); return r.width < 44 || r.height < 44; }).length;
  return { vw, vh, texts: items.length, cut: cut.slice(0, 8), overlaps: [...new Set(overlaps)].slice(0, 8), minFont: items.length ? Math.min(...items.map((i) => i.font).filter((f) => f > 0)) : null, touchControls: pad.length > 0, touchButtons: buttons.length, smallTouchTargets: small };
}

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const out = { views: [] };
  for (const v of VIEWS) {
    const ctx = await browser.newContext({ viewport: { width: v.w, height: v.h }, hasTouch: v.touch, isMobile: v.touch, deviceScaleFactor: 1, ignoreHTTPSErrors: true });
    const page = await ctx.newPage();
    const errors = [];
    page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
    page.on('console', (m) => { if (m.type() === 'error' && !/favicon|GPU stall|ReadPixels/.test(m.text())) errors.push(m.text().slice(0, 160)); });
    const t0 = Date.now();
    await page.goto(BASE + '/index.html');
    const booted = await page.waitForFunction(() => window.__prosper && window.__prosper.frames > 12, null, { timeout: 120000 }).then(() => true).catch(() => false);
    const loadMs = Date.now() - t0;
    await sleep(1200);
    const menu = await page.evaluate(measure).catch((e) => ({ error: String(e) }));
    await page.screenshot({ path: `${OUT}/${v.name}_menu.png` });
    const s0 = await page.evaluate(() => window.__prosper || null).catch(() => null);
    // start: a tap on the phone sizes, Enter then a click on the desktop sizes
    if (v.touch) {
      // tap the real Play/Start button where it is on this screen (a person would), not a guessed spot
      const btn = await page.evaluate(() => { const b = [...document.querySelectorAll('button,[role=button],div')].filter((e) => /^(play|start|deploy|begin|launch|new game)\b/i.test((e.innerText || '').trim()) && e.getBoundingClientRect().width > 20).sort((a, b) => a.getBoundingClientRect().width * a.getBoundingClientRect().height - b.getBoundingClientRect().width * b.getBoundingClientRect().height)[0]; if (!b) return null; const r = b.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2, inView: r.top >= 0 && r.bottom <= innerHeight && r.left >= 0 && r.right <= innerWidth }; });
      out.lastButton = btn;
      if (btn) await page.touchscreen.tap(btn.x, btn.y).catch(() => null); else await page.touchscreen.tap(v.w / 2, v.h * 0.6).catch(() => null);
    }
    else { await page.keyboard.press('Enter'); }
    await sleep(3500);
    const s1 = await page.evaluate(() => window.__prosper || null).catch(() => null);
    const started = !!(s1 && (!s0 || s1.scene_name !== s0.scene_name || (s1.state && s1.state.mode === 'playing')));
    const play = await page.evaluate(measure).catch((e) => ({ error: String(e) }));
    await page.screenshot({ path: `${OUT}/${v.name}_play.png` });
    out.views.push({ button: out.lastButton || null, view: v.name, size: `${v.w}x${v.h}`, booted, loadMs, started, menu, play, errors: [...new Set(errors)].slice(0, 5) });
    await ctx.close();
  }
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String((e && e.message) || e) })); process.exit(0); });
