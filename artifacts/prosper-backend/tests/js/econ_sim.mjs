// Headless idle sim: a greedy player (clicks 3x/s, buys the best coins-per-cost item) must reach the goal in a sane time.
import { Economy, BUILDINGS, UPGRADES, fmt } from '../../conductor/skill_seeds/phaser__management__small/units/econ_system/Economy.ts';

function play({ goal = 5_000_000, growth = 1.15, clicksPerSec = 3, expand = false, maxMin = 120, idle = false } = {}) {
  const e = new Economy({ goal, growth }), dt = 0.5; let t = 0, firstBuy = null, expansions = 0, purchases = 0;
  while (!e.won && t < maxMin * 60) {
    t += dt; e.tick(dt); if (!idle) for (let i = 0; i < clicksPerSec * dt; i++) e.click();
    if (!idle) for (;;) {
      // best payback: income gained per coin
      let best = null, bp = 0;
      for (const b of BUILDINGS) { const c = e.cost(b.id), p = e.rate(b.id) / c; if (e.coins >= c && p > bp) { bp = p; best = { k: 'b', id: b.id }; } }
      for (const u of e.available()) { if (e.coins < u.cost) continue; const gain = u.mult ? (e.owned[u.target] * e.rate(u.target) * (u.mult - 1)) : u.click * clicksPerSec; const p = gain / u.cost; if (p > bp) { bp = p; best = { k: 'u', id: u.id }; } }
      if (!best) break; if (best.k === 'b') e.buy(best.id); else e.upgrade(best.id); purchases++; if (firstBuy === null) firstBuy = t;
    }
    if (expand && e.expansionReady && e.total < e.goal * 0.5 && e.expansions < 1) { e.expand(); expansions++; }
  }
  return { won: e.won, minutes: +(t / 60).toFixed(1), firstBuySec: firstBuy, purchases, income: fmt(e.income), expansions, total: fmt(e.total) };
}
const out = { normal: play({}), noClicks: play({ clicksPerSec: 0 }), idleOnly: play({ idle: true, maxMin: 20 }), cheap: play({ growth: 1.1 }), pricey: play({ growth: 1.2 }), short: play({ goal: 100_000 }), expands: play({ expand: true }),
  saveRoundTrip: (() => { const a = new Economy(); a.earn(500); a.buy('bakery'); a.upgrade('c1'); const b = new Economy(); b.load(JSON.parse(JSON.stringify(a.save()))); return a.coins === b.coins && a.owned.bakery === b.owned.bakery && b.upgrades.has('c1'); })(),
  costRises: (() => { const e = new Economy(); const c0 = e.cost('bakery'); e.earn(1e9); e.buy('bakery'); return e.cost('bakery') > c0; })() };
console.log(JSON.stringify(out));
