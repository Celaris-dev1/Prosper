// node capture.cjs <runDir>: serve site/, open it, start the game, play, save frames + console errors + published state.
const { chromium } = require('playwright'); const http = require('http'); const fs = require('fs'); const path = require('path');
const run = path.resolve(process.argv[2]), root = path.join(run, 'site');
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.png': 'image/png', '.ogg': 'audio/ogg', '.jpg': 'image/jpeg' };
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); const t = fs.existsSync(f) && fs.statSync(f).isDirectory() ? path.join(f, 'index.html') : f;
  fs.readFile(t, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': MIME[path.extname(t)] || 'application/octet-stream' }); s.end(d); } }); });
(async () => {
  await new Promise((r) => srv.listen(0, r)); const port = srv.address().port;
  const browser = await chromium.launch({ headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  const errors = []; page.on('pageerror', (e) => errors.push('pageerror: ' + String(e.message).slice(0, 300))); page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 300)); });
  page.on('requestfailed', (r) => errors.push('404?: ' + r.url().slice(-80)));
  const shot = async (n) => page.screenshot({ path: path.join(run, n + '.png') });
  const state = async () => page.evaluate(() => { try { return JSON.parse(JSON.stringify(window.__prosperState || null)); } catch (e) { return null; } });
  await page.goto(`http://127.0.0.1:${port}/index.html`, { waitUntil: 'load', timeout: 60000 }).catch((e) => errors.push('goto: ' + e.message));
  await page.waitForTimeout(6000); await shot('0-title');
  await page.mouse.click(640, 360); await page.keyboard.press('Enter'); await page.waitForTimeout(2500); await shot('1-start'); const s0 = await state();
  const hold = async (keys, ms) => { for (const k of keys) await page.keyboard.down(k); await page.waitForTimeout(ms); for (const k of keys) await page.keyboard.up(k); };
  await hold(['KeyW'], 2500); await hold(['KeyW', 'KeyD'], 2000); await hold(['Space'], 1500); await shot('2-play');
  await hold(['KeyA'], 2000); await hold(['KeyS', 'Space'], 2500); await hold(['KeyW', 'KeyA'], 2500); await shot('3-play'); const s1 = await state();
  const info = await page.evaluate(() => { const c = document.querySelector('canvas'); return { canvas: c ? [c.width, c.height] : null, text: document.body.innerText.slice(0, 400) }; });
  fs.writeFileSync(path.join(run, 'capture.json'), JSON.stringify({ errors: [...new Set(errors)].slice(0, 12), state0: s0, state1: s1, info }, null, 1));
  await browser.close(); srv.close();
})();
