// Space-trader economy, pure (no three.js) so a bot can play whole careers headless.
// Four stations make some goods cheap and want others dear. Prices drift on their own, move against the player's own trades
// (buying pushes a price up, selling pushes it down, then it recovers), and every station buys for less than it sells for.
export const GOODS = {
  ore: { name: 'Ore', base: 40 }, food: { name: 'Food', base: 25 }, parts: { name: 'Parts', base: 90 }, tech: { name: 'Tech', base: 180 }, lux: { name: 'Luxuries', base: 320 },
};
export const GOOD_IDS = Object.keys(GOODS);
export const STATIONS = [
  { id: 'ferrous', name: 'Ferrous Hub', x: 0, z: 0, make: ['ore'], want: ['food', 'tech'], blurb: 'a mining platform' },
  { id: 'verdant', name: 'Verdant Orbital', x: 520, z: -180, make: ['food'], want: ['parts', 'lux'], blurb: 'hydroponic gardens' },
  { id: 'foundry', name: 'Helix Foundry', x: 240, z: 560, make: ['parts', 'tech'], want: ['ore', 'food'], blurb: 'a smelting yard' },
  { id: 'nova', name: 'Nova Port', x: -480, z: 420, make: ['lux'], want: ['ore', 'parts', 'tech'], blurb: 'a pleasure resort' },
];
export const SPREAD = 0.04;          // ask = price * (1 + SPREAD), bid = price * (1 - SPREAD)
export const IMPACT = 0.007;         // price shift per unit traded
export const TICK = 20;              // seconds between market ticks
export const FUEL_PRICE = 3, REPAIR_PRICE = 2, CARGO_UPGRADE = { cost: 400, add: 10, max: 2 };
const MAKE = 0.66, WANT = 1.45;

const mulberry = (a) => () => { a |= 0; a = (a + 0x6d2b79f5) | 0; let t = Math.imul(a ^ (a >>> 15), 1 | a); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);

export class Market {
  constructor({ seed = 1, volatility = 1, margin = 1 } = {}) {
    this.r = mulberry(seed); this.vol = volatility; this.margin = margin;      // margin scales how far production and demand move a price (hard < 1) this.t = 0; this.next = TICK; this.ticks = 0;
    this.book = {};
    for (const s of STATIONS) { this.book[s.id] = {}; for (const g of GOOD_IDS) this.book[s.id][g] = { drift: (this.r() - 0.5) * 0.2, impact: 0, shock: 0 }; }
  }
  station(id) { return STATIONS.find((s) => s.id === id); }
  /** The fair price of a good at a station (before the spread). */
  price(sid, g) {
    const s = this.station(sid), b = this.book[sid][g], base = GOODS[g].base, k0 = s.make.includes(g) ? MAKE : s.want.includes(g) ? WANT : 1, k = 1 + (k0 - 1) * this.margin;
    return clamp(base * k * (1 + b.drift) * (1 + b.impact) * (1 + (b.shock || 0)), base * 0.35, base * 3);      // shock: a price shift an event holds for a while
  }
  ask(sid, g) { return Math.max(2, Math.ceil(this.price(sid, g) * (1 + SPREAD))); }    // what you pay
  bid(sid, g) { return Math.max(1, Math.floor(this.price(sid, g) * (1 - SPREAD))); }    // what you get
  /** Advance time: every TICK seconds the drifts wander and the player's impact fades. */
  step(dt) {
    this.t += dt;
    while (this.t >= this.next) {
      this.next += TICK; this.ticks++;
      for (const sid in this.book) for (const g of GOOD_IDS) {
        const b = this.book[sid][g];
        b.drift = clamp(b.drift * 0.85 + (this.r() - 0.5) * 0.16 * this.vol, -0.3, 0.3);
        b.impact *= 0.85; if (Math.abs(b.impact) < 0.002) b.impact = 0;
      }
    }
  }
  /** Buy up to n units for a ship: limited by credits and free cargo. Returns { n, cost }. */
  buy(ship, sid, g, n) {
    let done = 0, cost = 0;
    while (done < n && ship.cargoUsed() < ship.cap) {
      const p = this.ask(sid, g); if (ship.credits < p) break;
      ship.credits -= p; cost += p; ship.cargo[g] = (ship.cargo[g] || 0) + 1; ship.paid[g] = (ship.paid[g] || 0) + p; done++;
      this.book[sid][g].impact += IMPACT;                  // each unit moves the price, so a big order costs more than n times the first price
    }
    return { n: done, cost };
  }
  /** Sell up to n units from the hold. Returns { n, gain, profit } (profit against what was paid). */
  sell(ship, sid, g, n) {
    let done = 0, gain = 0, cost = 0;
    const have = ship.cargo[g] || 0;
    while (done < n && done < have) {
      const p = this.bid(sid, g), avg = ship.paid[g] / (ship.cargo[g] || 1);
      ship.credits += p; gain += p; cost += avg; ship.paid[g] -= avg; ship.cargo[g]--; done++;
      this.book[sid][g].impact -= IMPACT;
    }
    if (!ship.cargo[g]) { delete ship.cargo[g]; delete ship.paid[g]; }
    return { n: done, gain, profit: gain - cost };
  }
}

/** The player's ship as pure data: credits, hold, fuel, hull. */
export class Hold {
  constructor({ credits = 500, cap = 20, fuel = 100, hull = 100 } = {}) {
    Object.assign(this, { credits, cap, fuel, maxFuel: fuel, hull, maxHull: hull, cargo: {}, paid: {}, upgrades: 0 });
  }
  cargoUsed() { return Object.values(this.cargo).reduce((a, b) => a + b, 0); }
  cargoValue(m, sid) { return Object.entries(this.cargo).reduce((a, [g, n]) => a + n * m.bid(sid, g), 0); }
  refuel(m_unused, units = Infinity) { const n = Math.min(Math.floor(this.maxFuel - this.fuel), units, Math.floor(this.credits / FUEL_PRICE)); this.fuel += n; this.credits -= n * FUEL_PRICE; return n; }
  repair(units = Infinity) { const n = Math.min(Math.ceil(this.maxHull - this.hull), units, Math.floor(this.credits / REPAIR_PRICE)); this.hull += n; this.credits -= n * REPAIR_PRICE; return n; }
  upgradeCargo() { if (this.upgrades >= CARGO_UPGRADE.max || this.credits < CARGO_UPGRADE.cost) return false; this.credits -= CARGO_UPGRADE.cost; this.cap += CARGO_UPGRADE.add; this.upgrades++; return true; }
}
/** Fuel burnt for a trip of `d` units at cruise (boost burns three times as much). */
export const fuelFor = (d, boost = false) => (d / 25) * (boost ? 3 : 1);
