// verify-mp.cjs — two-client multiplayer probe for 3D web games served by the Celaris backend.
//
//   NODE_PATH=$(npm root -g) node verify-mp.cjs <baseUrl> <outDir>
//
// Opens the game twice with ?online=1 (guests A and B, one room). Judges on window.__prosper.net, the
// state the game publishes: both connected, each sees the other, A moves under input, and B's view of
// A follows A's own view. Prints one JSON object on the last stdout line.
const { chromium } = require('playwright');

const BASE = process.argv[2], OUT = process.argv[3];
const W = +(process.env.G3D_W || 480), H = +(process.env.G3D_H || 270);
const BENIGN = /leaked at exit|Pages in use exist at exit|PagedAllocator|Build configuration|favicon|GPU stall|ReadPixels|WebGL: INVALID_OPERATION.*texImage/i;

(async () => {
  const browser = await chromium.launch({ ...require('./_chromium.cjs').exe(), headless: true, args: ['--use-gl=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] });
  const lines = [];
  const ctx = await browser.newContext({ viewport: { width: W, height: H }, ignoreHTTPSErrors: true });
  const open = async (guest) => {
    const p = await ctx.newPage();   // ctx ignores HTTPS errors: see verify-3d.cjs
    p.on('console', (m) => lines.push(`${guest}: ${m.type()}: ${m.text()}`));
    p.on('pageerror', (e) => lines.push(`${guest}: error: PAGEERROR ${e.message}`));
    await p.goto(`${BASE}/index.html?online=1&guest=${guest}&room=gate`);
    return p;
  };
  const net = (p) => p.evaluate(() => (window.__prosper && window.__prosper.net) || null).catch(() => null);
  const until = async (fn, ms) => { const t0 = Date.now(); while (Date.now() - t0 < ms) { const v = await fn(); if (v) return v; await new Promise((r) => setTimeout(r, 400)); } return null; };
  const dist = (a, b) => (a && b ? Math.hypot(a.x - b.x, a.z - b.z) : 0);
  const out = { a: {}, b: {} };

  const A = await open('gateA');
  const B = await open('gateB');
  out.a.connected = !!(await until(async () => { const n = await net(A); return n && n.connected ? n : null; }, 120000));
  out.b.connected = !!(await until(async () => { const n = await net(B); return n && n.connected ? n : null; }, 120000));
  if (out.a.connected && out.b.connected) {
    const sees = async (p, name) => until(async () => { const n = await net(p); return n && n.remotes.some((r) => r.name === name) && n.peers.length >= 2 ? n : null; }, 60000);
    const na = await sees(A, 'gateB'), nb = await sees(B, 'gateA');
    out.a.seesPeer = !!na; out.b.seesPeer = !!nb;
    if (na && nb) {
      await A.screenshot({ path: `${OUT}/mp_a_before.png` });
      const before = await net(A), bBefore = (await net(B)).remotes.find((r) => r.name === 'gateA');
      await A.keyboard.down('KeyW');
      const moved = await until(async () => { const n = await net(A); return n && n.local && before.local && dist(n.local, before.local) > 1.5 ? n : null; }, 60000);
      await A.keyboard.up('KeyW');
      out.a.moved = !!moved;
      if (moved) {
        // give B a moment, then compare B's view of A with A's own
        const follows = await until(async () => {
          const n = await net(B), r = n && n.remotes.find((x) => x.name === 'gateA');
          return r && bBefore && dist(r, bBefore) > 1.0 ? r : null;
        }, 30000);
        out.b.followed = !!follows;
        await new Promise((r) => setTimeout(r, 1500));
        const fa = await net(A), fb = await net(B);
        const ra = fb && fb.remotes.find((x) => x.name === 'gateA');
        out.gap = ra && fa && fa.local ? +dist(ra, fa.local).toFixed(2) : null;
        out.travel = +dist(fa.local, before.local).toFixed(2);
        await B.screenshot({ path: `${OUT}/mp_b_sees_a.png` });
      }
    }
  }
  out.errors = [...new Set(lines.filter((l) => /error|SCRIPT ERROR|Parse Error/i.test(l)).filter((l) => !BENIGN.test(l)))].slice(0, 12);
  out.console = lines.slice(0, 30);
  console.log(JSON.stringify(out));
  await browser.close();
})().catch((e) => { console.log(JSON.stringify({ fatal: String(e && e.message || e), a: {}, b: {}, errors: [], console: [] })); process.exit(0); });
