// Headless space trader: a bot plans trade runs against the real Market (no three.js). Proves the economy is winnable by trading well,
// not by doing nothing or trading at random, that prices stay sane, that trades move prices the way the rules say and that careers are deterministic.
import { Market, Hold, STATIONS, GOOD_IDS, GOODS, SPREAD, IMPACT, FUEL_PRICE, dist, fuelFor, CARGO_UPGRADE } from '../../conductor/skill_seeds/threejs__space_trader__small/units/economy_system/Market.js';

const SPEED = 42, GOAL = 6000, DOCK = 25;     // flying speed, credits to win, seconds a person spends docking and clicking through a trade
// best (good, from, to) by profit per second of flying, counting fuel and the price impact of the bot's own order
function plan(m, ship, here) {
  let best = null;
  for (const g of GOOD_IDS) for (const a of STATIONS) for (const b of STATIONS) {
    if (a.id === b.id) continue;
    const d = dist(a, b) + dist(STATIONS.find((s) => s.id === here), a);
    const A = m.ask(a.id, g), B = m.bid(b.id, g); let units = 0, profit = 0, spend = 0, run = 0;
    for (let i = 0; i < ship.cap; i++) { const c = A * (1 + IMPACT * i), r = B * (1 - IMPACT * i); if (spend + c > ship.credits || r <= c) break; spend += c; run += r - c; units++; }
    profit = run - fuelFor(d) * FUEL_PRICE;
    const rate = profit / (d / SPEED + 4);
    if (units > 0 && profit > 0 && (!best || rate > best.rate)) best = { g, from: a.id, to: b.id, profit, rate, units, d };
  }
  return best;
}
function career(seed, { skill = 1, volatility = 1, margin = 1, credits = 500, maxHours = 1 } = {}, rnd) {
  const m = new Market({ seed, volatility, margin }), ship = new Hold({ credits }); let here = 'ferrous', t = 0, trips = 0, lost = null;
  while (ship.credits < GOAL && t < maxHours * 3600) {
    let p = plan(m, ship, here);
    if (skill < 1 && rnd() > skill) { const a = STATIONS[Math.floor(rnd() * 4)], b = STATIONS[Math.floor(rnd() * 4)]; const g = GOOD_IDS[Math.floor(rnd() * 5)]; p = a.id !== b.id ? { g, from: a.id, to: b.id, d: dist(a, b), units: ship.cap } : null; }
    if (!p) { t += 30; m.step(30); if (t > 600 && ship.credits < 100) { lost = 'broke'; break; } continue; }
    const fly = (from, to) => { const d = dist(STATIONS.find((s) => s.id === from), STATIONS.find((s) => s.id === to)), secs = d / SPEED; const cost = Math.ceil(fuelFor(d)); const need = Math.max(0, cost - ship.fuel); ship.refuel(m, Math.ceil(need)); ship.fuel -= cost; t += secs; m.step(secs); };
    if (here !== p.from) fly(here, p.from);
    here = p.from; t += DOCK; m.step(DOCK); ship.refuel(m, 100);
    const bought = m.buy(ship, here, p.g, p.units);
    if (!bought.n) { t += 20; m.step(20); continue; }
    fly(here, p.to); here = p.to; t += DOCK; m.step(DOCK); m.sell(ship, here, p.g, 999); trips++;
    if (ship.upgrades < CARGO_UPGRADE.max && ship.credits > 1200) ship.upgradeCargo();
    if (ship.credits < 30 && !Object.keys(ship.cargo).length) { lost = 'broke'; break; }
  }
  return { won: ship.credits >= GOAL, minutes: Math.round(t / 60), trips, credits: Math.round(ship.credits), lost };
}
const seeds = Array.from({ length: 8 }, (_, i) => i + 1);
const rate = (o, rnd) => { let w = 0, mins = 0; for (const s of seeds) { const r = career(s, o, rnd); if (r.won) { w++; mins += r.minutes; } } return { winRate: w / seeds.length, avgMinutes: w ? Math.round(mins / w) : null }; };
const lcg = (s) => () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };

const out = {
  good: rate({}, lcg(1)), hard: rate({ volatility: 1.5, margin: 0.8, credits: 300 }, lcg(2)), easy: rate({ margin: 1.25, credits: 800 }, lcg(3)),
  random: rate({ skill: 0.0 }, lcg(4)),
  idle: (() => { const m = new Market({ seed: 1 }), ship = new Hold(); for (let i = 0; i < 200; i++) m.step(60); return { credits: ship.credits, won: ship.credits >= GOAL }; })(),
  bounds: (() => { const m = new Market({ seed: 3, volatility: 2.5 }); let lo = 9, hi = 0, spreadOk = true; for (let i = 0; i < 2000; i++) { m.step(20); for (const s of STATIONS) for (const g of GOOD_IDS) { const r = m.price(s.id, g) / GOODS[g].base; lo = Math.min(lo, r); hi = Math.max(hi, r); if (m.ask(s.id, g) <= m.bid(s.id, g)) spreadOk = false; } } return { lo: +lo.toFixed(2), hi: +hi.toFixed(2), spreadOk }; })(),
  production: (() => { const m = new Market({ seed: 1 }); const cheap = STATIONS.every((s) => s.make.every((g) => m.price(s.id, g) < GOODS[g].base * 0.9)), dear = STATIONS.every((s) => s.want.every((g) => m.price(s.id, g) > GOODS[g].base * 1.2)); return { cheap, dear }; })(),
  impact: (() => { const m = new Market({ seed: 1 }), s = new Hold({ credits: 99999, cap: 100 }); const p0 = m.ask('ferrous', 'ore'); const r = m.buy(s, 'ferrous', 'ore', 40); const p1 = m.ask('ferrous', 'ore'); const sold = m.sell(s, 'ferrous', 'ore', 40); const p2 = m.bid('ferrous', 'ore'); m.step(400); const p3 = m.ask('ferrous', 'ore'); return { p0, p1, p2, p3, bought: r.n, cost: r.cost, soldN: sold.n, loop: sold.profit < 0, avgPaid: r.cost / r.n }; })(),
  capacity: (() => { const m = new Market({ seed: 1 }), s = new Hold({ credits: 99999, cap: 20 }); const r = m.buy(s, 'ferrous', 'ore', 50); const broke = new Hold({ credits: 50, cap: 20 }); const r2 = m.buy(broke, 'ferrous', 'ore', 50); const s2 = new Hold({ credits: 99999 }); m.buy(s2, 'ferrous', 'ore', 5); const over = m.sell(s2, 'ferrous', 'ore', 99); return { bought: r.n, used: s.cargoUsed(), brokeBought: r2.n, brokeLeft: broke.credits >= 0, sold: over.n, empty: Object.keys(s2.cargo).length }; })(),
  services: (() => { const s = new Hold({ credits: 100, fuel: 100, hull: 100 }); s.fuel = 40; s.hull = 70; const f = s.refuel(null), after = s.credits; s.credits = 1000; const rp = s.repair(); const up1 = s.upgradeCargo(), up2 = s.upgradeCargo(), up3 = s.upgradeCargo(); return { refuelled: f, creditsAfterFuel: after, repaired: rp, hullFull: s.hull === 100, up: [up1, up2, up3], cap: s.cap, left: s.credits }; })(),
  determinism: (() => { const a = career(5, {}, lcg(9)), b = career(5, {}, lcg(9)), c = career(6, {}, lcg(9)); return { same: JSON.stringify(a) === JSON.stringify(b), differs: JSON.stringify(a) !== JSON.stringify(c) }; })(),
  fuel: { cross: fuelFor(dist(STATIONS[0], STATIONS[1])), boost: fuelFor(dist(STATIONS[0], STATIONS[1]), true) },
};
console.log(JSON.stringify(out));
