#!/usr/bin/env node
// visual_capture.cjs: screenshots of template seeds with the look layer on and off, for scripts/visual_score.py.
//   node visual_capture.cjs <seedsDir> <outDir> [seed ...]      (no seeds = every phaser__* and threejs__* seed with units/index.html)
// Per seed it writes <outDir>/<seed>/{on,off}_{title,play}.png and <outDir>/capture.json (console errors, whether the page booted).
const fs = require('fs'), path = require('path'), http = require('http');
const { chromium } = require('playwright');
const SEEDS = process.argv[2], OUT = process.argv[3], ONLY = process.argv.slice(4);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.wav': 'audio/wav', '.glb': 'model/gltf-binary', '.css': 'text/css' };
function serve(root) {
  return new Promise((ok) => {
    const s = http.createServer((q, r) => {
      let p = path.join(root, decodeURIComponent(q.url.split('?')[0])); if (p.endsWith('/')) p += 'index.html';
      fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); } else { r.writeHead(200, { 'content-type': TYPES[path.extname(p)] || 'application/octet-stream' }); r.end(d); } });
    }).listen(0, '127.0.0.1', () => ok(s));
  });
}
(async () => {
  const seeds = (ONLY.length ? ONLY : fs.readdirSync(SEEDS).filter((n) => /^(phaser|threejs)__/.test(n))).filter((n) => fs.existsSync(path.join(SEEDS, n, 'units', 'index.html')));
  const exe = process.env.PLAYWRIGHT_CHROMIUM_PATH || (fs.existsSync('/opt/pw-browsers/chromium') ? '/opt/pw-browsers/chromium' : undefined);
  const browser = await chromium.launch({ headless: true, executablePath: exe, args: ['--no-sandbox', '--enable-webgl', '--enable-webgl2', '--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const report = {};
  for (const seed of seeds) {
    fs.mkdirSync(path.join(OUT, seed), { recursive: true });
    const srv = await serve(path.join(SEEDS, seed, 'units')), base = 'http://127.0.0.1:' + srv.address().port;
    report[seed] = {};
    for (const mode of ['on', 'base', 'off']) {
      const rec = { errors: [], booted: false };
      try {
        const page = await browser.newPage({ viewport: { width: 960, height: 540 } });
        if (mode === 'off') await page.addInitScript(() => { window.PROSPER_LOOK = false; });
        if (mode === 'base') await page.addInitScript(() => { window.PROSPER_FX = false; });
        page.on('console', (m) => { if (m.type() === 'error') rec.errors.push(m.text().slice(0, 200)); });
        page.on('pageerror', (e) => rec.errors.push(String(e.message || e).slice(0, 200)));
        await page.goto(base + '/index.html', { waitUntil: 'load', timeout: 20000 });
        await sleep(3500);
        await page.screenshot({ path: path.join(OUT, seed, mode + '_title.png') });
        for (const k of ['Enter', 'Space']) { await page.keyboard.press(k); await sleep(250); }
        await page.mouse.click(480, 320); await sleep(250);
        for (const [k, ms] of [['ArrowRight', 500], ['ArrowUp', 200], ['KeyD', 400]]) { await page.keyboard.down(k); await sleep(ms); await page.keyboard.up(k); }
        await sleep(1200);
        await page.screenshot({ path: path.join(OUT, seed, mode + '_play.png') });
        rec.booted = true; await page.close();
      } catch (e) { rec.errors.push('capture: ' + String(e.message || e).slice(0, 200)); }
      report[seed][mode] = rec;
    }
    srv.close();
    process.stderr.write(seed + ' ' + (report[seed].on.booted ? 'ok' : 'FAIL') + '\n');
  }
  await browser.close();
  fs.writeFileSync(path.join(OUT, 'capture.json'), JSON.stringify(report, null, 1));
})();
