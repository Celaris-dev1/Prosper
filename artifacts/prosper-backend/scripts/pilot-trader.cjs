// pilot-trader.cjs: a scripted pilot flies Starlane the way a player would: out of the start, dock, buy what is cheap through the real trade screen,
// fly to a station that wants it, sell. Reports credits before and after and saves screenshots.
//   NODE_PATH=$(npm root -g) node pilot-trader.cjs <baseUrl> <outDir> [good] [from] [to]
const { chromium } = require('playwright');
const BASE = process.argv[2], OUT = process.argv[3], GOOD = process.argv[4] || 'Ore', FROM = process.argv[5] || 'ferrous', TO = process.argv[6] || 'foundry';
const FIELDS = [[260, -90, 70], [120, 330, 60], [-230, 200, 80], [330, 190, 55], [-120, -200, 65]];
const POS = { ferrous: [0, 0], verdant: [520, -180], foundry: [240, 560], nova: [-480, 420] };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const page = await (await browser.newContext({ viewport: { width: 800, height: 450 } })).newPage();
  const errors = []; page.on('pageerror', (e) => errors.push(e.message)); page.on('console', (m) => { if (m.type() === 'error' && !/favicon|GPU stall|ReadPixels/.test(m.text())) errors.push(m.text().slice(0, 160)); });
  const S = () => page.evaluate(() => (window.__prosper && window.__prosper.state) || {}).catch(() => ({}));
  const shot = (n) => page.screenshot({ path: `${OUT}/${n}.png` });
  const log = [];
  await page.goto(BASE + '/index.html'); await page.waitForFunction(() => window.__prosper && window.__prosper.frames > 12, null, { timeout: 120000 }); await sleep(1200);
  await shot('00_menu'); await page.keyboard.press('Enter'); await sleep(2500); await shot('01_start');
  const clickBtn = (rowText, label) => page.evaluate(([row, lab]) => { const r = [...document.querySelectorAll('.st-row')].find((e) => e.innerText.includes(row)); const b = r && [...r.querySelectorAll('button')].find((x) => x.innerText.trim() === lab); if (b && !b.disabled) { b.click(); return true; } return false; }, [rowText, label]);
  const clickText = (label) => page.evaluate((lab) => { const b = [...document.querySelectorAll('.st-card button')].find((x) => x.innerText.trim().startsWith(lab)); if (b && !b.disabled) { b.click(); return true; } return false; }, label);
  async function flyTo(name, maxSec = 240) {
    const [tx, tz] = POS[name], t0 = Date.now(); let docked = false, held = new Set(), last = Date.now(), shots = 0;
    const hold = async (k, on) => { if (on && !held.has(k)) { await page.keyboard.down(k); held.add(k); } else if (!on && held.has(k)) { await page.keyboard.up(k); held.delete(k); } };
    while ((Date.now() - t0) / 1000 < maxSec) {
      const s = await S(); if (s.docked === name) { docked = true; break; }
      // steer around an asteroid field that lies on the straight line (a player reads the 'steer around it' warning and the radar)
      let ax = tx, az = tz;
      for (const [fx, fz, fr] of FIELDS) {
        const vx = tx - s.x, vz = tz - s.z, L = Math.hypot(vx, vz) || 1, t = Math.max(0, Math.min(1, ((fx - s.x) * vx + (fz - s.z) * vz) / (L * L))), px = s.x + vx * t, pz = s.z + vz * t;
        const off = Math.hypot(fx - px, fz - pz), ahead = Math.hypot(fx - s.x, fz - s.z) < fr + 220 && t > 0 && t < 1;
        if (ahead && off < fr + 30 && Math.hypot(tx - fx, tz - fz) > fr + 30) { const nx = (px - fx) || -vz / L, nz = (pz - fz) || vx / L, nl = Math.hypot(nx, nz) || 1; ax = fx + (nx / nl) * (fr + 45); az = fz + (nz / nl) * (fr + 45); break; }
      }
      const dx = ax - s.x, dz = az - s.z, d = Math.hypot(tx - s.x, tz - s.z); let diff = Math.atan2(dx, dz) - (s.heading || 0); while (diff > Math.PI) diff -= 2 * Math.PI; while (diff < -Math.PI) diff += 2 * Math.PI;
      await hold('KeyA', diff > 0.12); await hold('KeyD', diff < -0.12);
      const slow = d < 70; await hold('KeyW', !slow || s.speed < 12); await hold('KeyS', slow && s.speed > 18 || (d < 40 && s.speed > 10));
      await hold('Space', s.pirates > 0);
      await hold('ShiftLeft', d > 200 && Math.abs(diff) < 0.3 && s.fuel > 40);
      if (d < 24 && s.speed < 16) { await page.keyboard.press('KeyE'); await sleep(400); }
      if (Date.now() - last > 9000) { last = Date.now(); await shot('fly_' + name + '_' + (++shots)); }
      await sleep(250);
    }
    for (const k of [...held]) await page.keyboard.up(k);
    return docked;
  }
  const out = { errors, steps: [] };
  const s0 = await S(); out.start = { credits: s0.credits, fuel: s0.fuel };
  let ok = await flyTo(FROM, 120); out.steps.push(['dock ' + FROM, ok]);
  if (ok) {
    await sleep(500); await shot('02_dock_' + FROM);
    for (let i = 0; i < 5; i++) { await clickBtn(GOOD, 'BUY 5'); await sleep(80); }
    await clickText('REFUEL'); await sleep(200); await shot('03_bought');
    const s1 = await S(); out.afterBuy = { credits: s1.credits, cargo: s1.cargo, fuel: s1.fuel };
    await clickText('UNDOCK'); await sleep(800);
    const ok2 = await flyTo(TO, 300); out.steps.push(['dock ' + TO, ok2]);
    if (ok2) {
      await sleep(500); await shot('04_dock_' + TO); await clickBtn(GOOD, 'SELL ALL'); await sleep(300); await shot('05_sold');
      const s2 = await S(); out.afterSell = { credits: s2.credits, cargo: s2.cargo, trades: s2.trades, fuel: s2.fuel, hull: s2.hull };
      await clickText('UNDOCK'); await sleep(500);
    }
  }
  const last = await S(); out.final = { credits: last.credits, dockings: last.dockings, trades: last.trades, pirates: last.pirates, mode: last.mode };
  await shot('99_end'); console.log(JSON.stringify(out)); await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String((e && e.message) || e) })); process.exit(0); });
