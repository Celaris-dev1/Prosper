// node aa_capture.cjs <unitsDir> <outDir>: serve the built game, start it, play it with a fixed input script, and save
// three gameplay frames plus measurements the AA bar needs: how much of the screen the HUD covers, console errors.
const { chromium } = require('playwright'); const http = require('http'); const fs = require('fs'); const path = require('path');
const root = path.resolve(process.argv[2]), out = path.resolve(process.argv[3]); fs.mkdirSync(out, { recursive: true });
const MIME = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.glb': 'model/gltf-binary', '.gltf': 'model/gltf+json', '.png': 'image/png', '.jpg': 'image/jpeg', '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.css': 'text/css', '.svg': 'image/svg+xml', '.bin': 'application/octet-stream', '.hdr': 'application/octet-stream', '.ktx2': 'application/octet-stream' };
const srv = http.createServer((q, s) => { const f = path.join(root, decodeURIComponent(q.url.split('?')[0])); const t = fs.existsSync(f) && fs.statSync(f).isDirectory() ? path.join(f, 'index.html') : f;
  fs.readFile(t, (e, d) => { if (e) { s.writeHead(404); s.end(); } else { s.writeHead(200, { 'content-type': MIME[path.extname(t)] || 'application/octet-stream' }); s.end(d); } }); });
// Share of the screen that is not the game's canvas: sample a grid and ask which element is on top at each point.
// Share of the screen covered by page elements drawn over the game (HUD panels, text, buttons). Overlays usually have
// pointer-events: none, which elementFromPoint skips, so every visible element's box is rasterised onto a 32x18 grid.
const hudShare = () => { const c = document.querySelector('canvas'); if (!c) return null; const W = innerWidth, H = innerHeight, G = new Uint8Array(32 * 18);
  for (const el of document.body.querySelectorAll('*')) {
    if (el === c || el.contains(c) || el.tagName === 'SCRIPT' || el.tagName === 'STYLE') continue;
    const st = getComputedStyle(el); if (st.display === 'none' || st.visibility === 'hidden' || parseFloat(st.opacity) < 0.15) continue;
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2 || r.right < 0 || r.bottom < 0 || r.left > W || r.top > H) continue;
    const bg = st.backgroundColor, painted = (bg && bg !== 'transparent' && !/rgba\([^)]*,\s*0(\.0+)?\)$/.test(bg)) || st.backgroundImage !== 'none' || (st.borderStyle !== 'none' && parseFloat(st.borderWidth) > 0);
    const own = [...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim()) || ['IMG', 'BUTTON', 'SVG', 'svg', 'CANVAS', 'PROGRESS'].includes(el.tagName);
    if (!painted && !own) continue;
    if (r.width * r.height > W * H * 0.9 && !own) continue;   // a full-screen tint or vignette is not HUD
    for (let y = 0; y < 18; y++) for (let x = 0; x < 32; x++) { const px = (x + 0.5) * W / 32, py = (y + 0.5) * H / 18; if (px >= r.left && px <= r.right && py >= r.top && py <= r.bottom) G[y * 32 + x] = 1; }
  }
  return G.reduce((a, b) => a + b, 0) / G.length; };
(async () => {
  await new Promise((r) => srv.listen(0, r)); const port = srv.address().port;
  const browser = await chromium.launch({ headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--autoplay-policy=no-user-gesture-required'] });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 }, deviceScaleFactor: 1 });
  await page.addInitScript(() => { window.PROSPER_LOOK_TIER = 'high'; });
  if (process.env.AA_LOOK) await page.addInitScript((L) => { window.PROSPER_LOOK_OVERRIDE = JSON.parse(L); }, process.env.AA_LOOK);   // lighting variant to judge   // judge what a GPU player sees, not the software-render fallback
  if (process.env.AA_CAMERA) await page.addInitScript((C) => { window.PROSPER_CAMERA = JSON.parse(C); }, process.env.AA_CAMERA);   // framing variant to judge
  if (process.env.AA_STYLE) await page.addInitScript((C) => { window.PROSPER_STYLE = JSON.parse(C); }, process.env.AA_STYLE);   // style variant to judge
  if (process.env.AA_INIT) await page.addInitScript(process.env.AA_INIT);   // free-form JS run before the page: quick runtime experiments
  const errors = []; page.on('pageerror', (e) => errors.push('pageerror: ' + String(e.message).slice(0, 300)));
  page.on('console', (m) => { if (m.type() === 'error') errors.push('console: ' + m.text().slice(0, 300)); });
  const shot = (n) => page.screenshot({ path: path.join(out, n + '.png') });
  await page.goto(`http://127.0.0.1:${port}/index.html`, { waitUntil: 'load', timeout: 60000 }).catch((e) => errors.push('goto: ' + e.message));
  await page.waitForTimeout(6000); await shot('0-title');
  // start the way the play gate does: click, Enter, Space; also press any visible start-like button
  await page.mouse.click(640, 360).catch(() => {}); await page.keyboard.press('Enter'); await page.waitForTimeout(800); await page.keyboard.press('Space');
  await page.evaluate(() => { for (const b of document.querySelectorAll('button')) if (/start|play|begin|race|go/i.test(b.innerText) && b.offsetParent) { b.click(); break; } }).catch(() => {});
  await page.waitForTimeout(3000);
  const hold = async (keys, ms) => { for (const k of keys) await page.keyboard.down(k); await page.waitForTimeout(ms); for (const k of keys) await page.keyboard.up(k); };
  const huds = [];
  await hold(['KeyW'], 2500); await shot('1-play'); huds.push(await page.evaluate(hudShare).catch(() => null));
  await hold(['KeyW', 'KeyD'], 2500); await hold(['Space'], 600); await shot('2-play'); huds.push(await page.evaluate(hudShare).catch(() => null));
  await hold(['KeyA', 'KeyW'], 3000); await shot('3-play'); huds.push(await page.evaluate(hudShare).catch(() => null));
  const state = await page.evaluate(() => { try { return JSON.parse(JSON.stringify(window.__prosperState || null)); } catch (e) { return null; } }).catch(() => null);
  const h = huds.filter((x) => typeof x === 'number');
  fs.writeFileSync(path.join(out, 'capture.json'), JSON.stringify({ errors: [...new Set(errors)].slice(0, 12), hud: h.length ? Math.min(...h) : null, huds, state }, null, 1));
  await browser.close(); srv.close();
})().catch((e) => { fs.writeFileSync(path.join(out, 'capture.json'), JSON.stringify({ fatal: String(e && e.message || e) })); process.exit(1); });
