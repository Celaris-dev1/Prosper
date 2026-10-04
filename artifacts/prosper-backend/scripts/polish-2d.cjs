// polish-2d.cjs: measurable polish checks for a Phaser build at several screen sizes, with touch emulation on the phone sizes.
//
//   NODE_PATH=$(npm root -g) node polish-2d.cjs <baseUrl> <outDir>
//
// Phaser draws its text on a canvas, so the DOM checks of polish-3d.cjs do not apply. This reads the live scene instead: for every visible
// Text object it reports the size it is shown at (font size times the canvas scale), its contrast against what is behind it (WCAG ratio of the
// fill, or of its outline when that is better, against the screenshot around it), whether it is cut off by the canvas edge, and for every
// interactive object whether the touch target is at least 44 px on screen. Also: does a tap start the game, does the canvas fit the viewport.
// Prints one JSON object on the last stdout line.
const { chromium } = require('playwright');
const BASE = process.argv[2], OUT = process.argv[3];
const VIEWS = [
  { name: 'desktop', w: 1280, h: 720, touch: false },
  { name: 'laptop', w: 800, h: 600, touch: false },
  { name: 'phone_landscape', w: 844, h: 390, touch: true },
  { name: 'phone_portrait', w: 390, h: 844, touch: true },
];
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// runs in the page
async function measure(pngB64) {
  const g = window.game; if (!g || !g.scene) return { error: 'no game' };
  const cv = g.canvas, r = cv.getBoundingClientRect(), k = r.width / g.config.width, vw = innerWidth, vh = innerHeight;
  const img = new Image(); img.src = 'data:image/png;base64,' + pngB64; await img.decode();
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const x = c.getContext('2d', { willReadFrequently: true }); x.drawImage(img, 0, 0);
  const lum = (R, G, B) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(R) + 0.7152 * f(G) + 0.0722 * f(B); };
  const css = (s) => { const t = document.createElement('canvas').getContext('2d'); t.fillStyle = s || '#fff'; const v = t.fillStyle; const m = /^#([0-9a-f]{6})$/i.exec(v); if (m) { const n = parseInt(m[1], 16); return [n >> 16, (n >> 8) & 255, n & 255]; } const q = /rgba?\((\d+), (\d+), (\d+)/.exec(v); return q ? [+q[1], +q[2], +q[3]] : [255, 255, 255]; };
  const ratio = (a, b) => { const hi = Math.max(a, b), lo = Math.min(a, b); return (hi + 0.05) / (lo + 0.05); };
  const texts = [], targets = [];
  for (const sc of g.scene.getScenes(true)) {
    for (const o of sc.children.list) {
      if (!o.visible || o.alpha === 0) continue;
      if (o.type === 'Text' && String(o.text).trim()) {
        const b = o.getBounds(), font = parseFloat(o.style.fontSize) || 0;
        const px = { l: Math.max(0, Math.floor(r.left + b.x * k - 6)), t: Math.max(0, Math.floor(r.top + b.y * k - 6)) };
        const w = Math.min(img.width - px.l, Math.ceil(b.width * k + 12)), h = Math.min(img.height - px.t, Math.ceil(b.height * k + 12));
        if (w < 2 || h < 2) continue;
        const d = x.getImageData(px.l, px.t, w, h).data; let sum = 0, n = 0; const ix = Math.ceil(6), iy = Math.ceil(6);
        for (let yy = 0; yy < h; yy++) for (let xx = 0; xx < w; xx++) { if (xx > ix && xx < w - ix && yy > iy && yy < h - iy) continue; const i = (yy * w + xx) * 4; sum += lum(d[i], d[i + 1], d[i + 2]); n++; }
        const bg = n ? sum / n : 0, fill = css(o.style.color), fl = lum(fill[0], fill[1], fill[2]);
        let cr = ratio(fl, bg);
        if (o.style.strokeThickness >= 2) { const s = css(o.style.stroke); cr = Math.max(cr, ratio(fl, lum(s[0], s[1], s[2]))); }
        texts.push({ text: String(o.text).replace(/\s+/g, ' ').slice(0, 26), shown: +(font * k).toFixed(1), contrast: +cr.toFixed(2), cut: (b.x < -1 || b.y < -1 || b.x + b.width > g.config.width + 1 || b.y + b.height > g.config.height + 1) });
      }
      if (o.input && o.input.enabled) { const b = o.getBounds(), ha = o.input.hitArea; const hw = ha && typeof ha.width === 'number' ? ha.width * Math.abs(o.scaleX) : b.width, hh = ha && typeof ha.height === 'number' ? ha.height * Math.abs(o.scaleY) : b.height; targets.push({ w: +(hw * k).toFixed(0), h: +(hh * k).toFixed(0), what: String(o.text || o.texture && o.texture.key || o.type).slice(0, 20) }); }
    }
  }
  return {
    vw, vh, canvas: { w: Math.round(r.width), h: Math.round(r.height), fits: r.left >= -1 && r.top >= -1 && r.right <= vw + 1 && r.bottom <= vh + 1 }, scale: +k.toFixed(2), texts: texts.length,
    minShown: texts.length ? Math.min(...texts.map((t) => t.shown)) : null, lowContrast: texts.filter((t) => t.contrast < 3).map((t) => `${t.text} ${t.contrast}`).slice(0, 6),
    cut: texts.filter((t) => t.cut).map((t) => t.text).slice(0, 6), smallTargets: targets.filter((t) => t.w < 44 || t.h < 44).map((t) => `${t.what} ${t.w}x${t.h}`).slice(0, 6), targets: targets.length,
  };
}

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const out = { views: [] };
  for (const v of VIEWS) {
    const ctx = await browser.newContext({ viewport: { width: v.w, height: v.h }, hasTouch: v.touch, isMobile: v.touch, deviceScaleFactor: 1 });
    const page = await ctx.newPage(); const errors = [];
    page.on('pageerror', (e) => errors.push('PAGEERROR ' + e.message));
    page.on('console', (m) => { if (m.type() === 'error' && !/favicon|GPU stall|ReadPixels/.test(m.text())) errors.push(m.text().slice(0, 160)); });
    const t0 = Date.now();
    await page.goto(BASE + '/index.html');
    const booted = await page.waitForFunction(() => window.game && window.game.scene && window.game.scene.getScenes(true).length > 0, null, { timeout: 60000 }).then(() => true).catch(() => false);
    const loadMs = Date.now() - t0; await sleep(1500);
    const shot = async (name) => { const b = await page.screenshot({ path: `${OUT}/${v.name}_${name}.png` }); return b.toString('base64'); };
    const before = await page.evaluate(() => window.game.scene.getScenes(true).map((s) => s.sys.settings.key)).catch(() => []);
    const menu = await page.evaluate(measure, await shot('menu')).catch((e) => ({ error: String(e) }));
    const keys = () => page.evaluate(() => window.game.scene.getScenes(true).map((s) => s.sys.settings.key)).catch(() => []);
    const inGame = (ks) => ks.some((k) => /^(game|play|level|world|main_game|gameplay)/i.test(k) && !/over|menu|pause|hud|ui/i.test(k));
    // the rotate hint (a phone held upright with a landscape game) asks to turn the phone; a player who stays upright taps "Play anyway"
    out.rotateHint = out.rotateHint || {};
    const hint = await page.evaluate(() => { const h = document.querySelector('[data-prosper="rotate-hint"]'); if (!h || getComputedStyle(h).display === 'none') return null; const b = h.querySelector('button').getBoundingClientRect(); return { x: b.left + b.width / 2, y: b.top + b.height / 2 }; });
    out.rotateHint[v.name] = !!hint;
    if (hint) { await page.touchscreen.tap(hint.x, hint.y).catch(() => null); await sleep(600); }
    if (v.touch) {   // tap the real start control where it is on this screen: the largest interactive object, else the middle of the canvas
      const spot = await page.evaluate(() => { const g = window.game, r = g.canvas.getBoundingClientRect(), k = r.width / g.config.width; let best = null;
        for (const sc of g.scene.getScenes(true)) for (const o of sc.children.list) { if (!o.visible || !(o.input && o.input.enabled)) continue; const b = o.getBounds(), a = b.width * b.height; if (!best || a > best.a) best = { a, x: r.left + (b.x + b.width / 2) * k, y: r.top + (b.y + b.height / 2) * k }; }
        return best || { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
      await page.touchscreen.tap(Math.round(spot.x), Math.round(spot.y)).catch(() => null);
    } else await page.keyboard.press('Enter');
    await sleep(2500);
    if (!inGame(await keys())) { if (v.touch) await page.touchscreen.tap(Math.round(v.w / 2), Math.round(v.h / 2)).catch(() => null); else await page.keyboard.press('Space'); await sleep(2000); }
    const after = await keys();
    const started = inGame(after) || (before.length > 0 && after.join() !== before.join());
    const play = await page.evaluate(measure, await shot('play')).catch((e) => ({ error: String(e) }));
    out.views.push({ view: v.name, size: `${v.w}x${v.h}`, booted, loadMs, started, menu, play, errors: [...new Set(errors)].slice(0, 5) });
    await ctx.close();
  }
  console.log(JSON.stringify(out)); await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String((e && e.message) || e) })); process.exit(0); });
