// Hexhaven city simulation: terrain generation, buildings with adjacency bonuses, food/housing/population, a day limit and a score.
// Pure (no three.js) so a bot can play whole cities headless and the balance is tested, not assumed.
import { disc, neighbours, key, distance } from '../hex_system/Hex.js';

export const TERRAIN = { grass: 'grass', forest: 'grass-forest', hill: 'grass-hill', stone: 'stone', rock: 'stone-hill', mountain: 'stone-mountain', sand: 'sand', desert: 'sand-desert', water: 'water' };
const BUILDABLE_ON = { grass: ['grass', 'sand'], forest: ['forest'], stone: ['stone', 'rock', 'mountain', 'hill'] };

export const BUILDINGS = {
  house:  { name: 'House', model: 'building-house', on: 'grass', cost: { wood: 8, coins: 10 }, housing: 4, key: '1', info: 'Homes for 4 citizens' },
  farm:   { name: 'Farm', model: 'building-farm', on: 'grass', cost: { wood: 6, coins: 8 }, food: 3, key: '2', info: 'Grows 3 food a day; mills next to it add 50% each' },
  lumber: { name: 'Lumber camp', model: 'dirt-lumber', on: 'forest', cost: { coins: 10 }, wood: 3, key: '3', info: 'Cuts 3 wood a day (build it on a forest)' },
  mine:   { name: 'Mine', model: 'building-mine', on: 'stone', cost: { wood: 10, coins: 15 }, stone: 2, key: '4', info: 'Digs 2 stone a day (build it on rock)' },
  mill:   { name: 'Mill', model: 'building-mill', on: 'grass', cost: { wood: 14, stone: 6, coins: 25 }, key: '5', info: 'Boosts each neighbouring farm by 50%' },
  market: { name: 'Market', model: 'building-market', on: 'grass', cost: { wood: 12, stone: 6, coins: 20 }, coins: 2, key: '6', info: '2 coins a day, +0.5 for each neighbouring house' },
};
export const HUB = { name: 'Castle', model: 'building-castle', housing: 6, coins: 3 };
export const ORDER = Object.keys(BUILDINGS);

export const DIFFICULTY = { easy: { cost: 0.75, eat: 0.8, start: 1.3 }, normal: { cost: 1, eat: 1, start: 1 }, hard: { cost: 1.4, eat: 1.3, start: 0.7 } };
export const EAT = 0.2, TAX = 0.3;

// deterministic PRNG so a seed always makes the same island
export const rng = (seed) => { let s = (seed | 0) >>> 0 || 1; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; };
function noise(seed, scale) {   // smooth value noise on the plane
  const r = rng(seed), g = []; for (let i = 0; i < 4096; i++) g.push(r() * 2 - 1);
  const at = (x, y) => g[(((x * 73856093) ^ (y * 19349663)) >>> 0) % 4096], f = (t) => t * t * (3 - 2 * t);
  return (x, y) => { x /= scale; y /= scale; const x0 = Math.floor(x), y0 = Math.floor(y), tx = f(x - x0), ty = f(y - y0);
    const a = at(x0, y0), b = at(x0 + 1, y0), c = at(x0, y0 + 1), d = at(x0 + 1, y0 + 1); return (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty; };
}

/** A radius-R island. The centre is always grass, and the terrain is topped up so there is always enough
 *  grass, forest and rock to win (the extra cells are picked with the same seeded PRNG, so a seed is always the same island). */
export function generate(seed = 1, radius = 7) {
  const h = noise(seed, 3.2), m = noise(seed + 11, 2.6), cells = new Map(), pick = rng(seed + 5);
  for (const [q, r] of disc(radius)) {
    const d = distance(0, 0, q, r), edge = d / radius, hv = h(q + r / 2, r) * 0.5 + 0.38 - Math.pow(edge, 3) * 0.95, mv = m(q, r);
    let t = 'grass';
    if (d <= 1) t = 'grass';
    else if (d >= radius || hv < 0.02) t = 'water';
    else if (hv > 0.45) t = hv > 0.62 ? 'mountain' : 'rock';
    else if (hv > 0.36) t = 'hill';
    else if (mv > 0.18) t = 'forest';
    else if (hv < 0.08 && d >= radius - 2) t = 'sand';
    cells.set(key(q, r), { q, r, t, b: null });
  }
  const all = [...cells.values()], n = (f) => all.filter(f).length;
  const convert = (from, to, need, minD, maxD) => {
    const pool = all.filter((c) => from.includes(c.t) && distance(0, 0, c.q, c.r) >= minD && distance(0, 0, c.q, c.r) <= maxD);
    while (need > 0 && pool.length) { pool.splice(Math.floor(pick() * pool.length), 1)[0].t = to; need--; }
  };
  const MINING = ['hill', 'rock', 'mountain', 'stone'];
  const fill = (from, to, target, count) => { for (const [lo, hi] of [[2, radius - 1], [1, radius]]) convert(from, to, target - count(), lo, hi); };
  fill(['grass'], 'forest', 10, () => n((c) => c.t === 'forest'));
  fill(['grass'], 'rock', 6, () => n((c) => MINING.includes(c.t)));
  fill(['water', 'sand'], 'grass', 44, () => n((c) => c.t === 'grass'));
  return { cells, seed, radius };
}

export class City {
  constructor({ seed = 1, radius = 7, goal = 80, days = 90, difficulty = 'normal' } = {}) {
    this.diff = DIFFICULTY[difficulty] || DIFFICULTY.normal; this.difficulty = difficulty;
    Object.assign(this, { goal, limit: days, radius });
    const g = generate(seed, radius); this.seed = g.seed; this.cells = g.cells;
    this.res = { wood: Math.round(30 * this.diff.start), stone: Math.round(6 * this.diff.start), food: Math.round(24 * this.diff.start), coins: Math.round(70 * this.diff.start) };
    this.pop = 4; this.day = 0; this.won = false; this.lost = false; this.starving = false; this.events = []; this.built = 0;
    this.cells.get(key(0, 0)).b = 'hub';
  }
  cell(q, r) { return this.cells.get(key(q, r)) || null; }
  owned(id) { let n = 0; for (const c of this.cells.values()) if (c.b === id) n++; return n; }
  /** Each building of a kind makes the next one dearer, so spamming one kind stops paying. */
  cost(id) { const c = {}, f = Math.pow(1.06, this.owned(id)); for (const [k, v] of Object.entries(BUILDINGS[id].cost)) c[k] = Math.ceil(v * this.diff.cost * f); return c; }
  affordable(id) { const c = this.cost(id); return Object.entries(c).every(([k, v]) => this.res[k] >= v); }
  why(id, q, r) {   // null when the building can go there, otherwise the reason
    const c = this.cell(q, r), def = BUILDINGS[id]; if (!c) return 'off the island'; if (this.won || this.lost) return 'the game is over';
    if (c.b) return 'occupied'; if (!BUILDABLE_ON[def.on].includes(c.t)) return `needs ${def.on === 'forest' ? 'a forest' : def.on === 'stone' ? 'rock' : 'grass'}`;
    if (!this.affordable(id)) return 'not enough resources'; return null;
  }
  canBuild(id, q, r) { return this.why(id, q, r) === null; }
  build(id, q, r) {
    if (!this.canBuild(id, q, r)) return false;
    for (const [k, v] of Object.entries(this.cost(id))) this.res[k] -= v;
    const c = this.cell(q, r); c.b = id; this.built++; this.events.push(['build', id, q, r]); return true;
  }
  demolish(q, r) {
    const c = this.cell(q, r); if (!c || !c.b || c.b === 'hub') return false;
    for (const [k, v] of Object.entries(this.cost(c.b))) this.res[k] += Math.floor(v * 0.5);
    this.events.push(['demolish', c.b, q, r]); c.b = null; return true;
  }
  near(q, r, id) { return neighbours(q, r).filter(([a, b]) => { const c = this.cell(a, b); return c && c.b === id; }).length; }
  housing() { let h = 0; for (const c of this.cells.values()) if (c.b === 'hub') h += HUB.housing; else if (c.b) h += BUILDINGS[c.b].housing || 0; return h; }
  /** Daily production per resource, including adjacency bonuses (and the tax coins and the food the citizens eat). */
  rates() {
    const p = { wood: 0, stone: 0, food: 0, coins: 0 };
    for (const c of this.cells.values()) {
      if (!c.b) continue;
      if (c.b === 'hub') { p.coins += HUB.coins; continue; }
      const d = BUILDINGS[c.b];
      if (c.b === 'farm') p.food += d.food * (1 + 0.5 * Math.min(2, this.near(c.q, c.r, 'mill')));
      else if (c.b === 'market') p.coins += d.coins + 0.5 * this.near(c.q, c.r, 'house');
      else if (c.b === 'mine') p.stone += d.stone + (c.t === 'mountain' ? 1 : 0);
      else { if (d.wood) p.wood += d.wood; if (d.stone) p.stone += d.stone; if (d.food) p.food += d.food; if (d.coins) p.coins += d.coins; }
    }
    p.coins += this.pop * TAX; p.food -= this.pop * EAT * this.diff.eat;
    return p;
  }
  tick() {
    if (this.won || this.lost) return;
    this.day++; const p = this.rates();
    for (const k of Object.keys(this.res)) this.res[k] = Math.max(0, +(this.res[k] + p[k]).toFixed(3));
    this.starving = this.res.food <= 0 && p.food < 0;
    if (this.starving) { if (this.day % 3 === 0 && this.pop > 2) { this.pop--; this.events.push(['starve']); } }
    else if (this.pop < this.housing() && this.res.food > this.pop * EAT) { this.pop = Math.min(this.housing(), this.pop + Math.max(1, Math.min(3, Math.ceil(this.pop * 0.06)))); this.events.push(['grow']); }
    else if (this.pop > this.housing()) this.pop = this.housing();
    if (this.pop >= this.goal) { this.won = true; this.events.push(['won']); }
    else if (this.day >= this.limit) { this.lost = true; this.events.push(['lost']); }
  }
  score() { return Math.round(this.pop * 20 + Math.max(0, this.limit - this.day) * (this.won ? 6 : 0) + (this.res.wood + this.res.stone + this.res.food + this.res.coins) / 10); }
  save() { return { seed: this.seed, radius: this.radius, goal: this.goal, limit: this.limit, difficulty: this.difficulty, res: { ...this.res }, pop: this.pop, day: this.day, built: this.built, b: [...this.cells.values()].filter((c) => c.b).map((c) => [c.q, c.r, c.b]) }; }
  static load(s) { const c = new City({ seed: s.seed, radius: s.radius, goal: s.goal, days: s.limit, difficulty: s.difficulty }); for (const x of c.cells.values()) x.b = null; c.res = { ...s.res }; c.pop = s.pop; c.day = s.day; c.built = s.built; for (const [q, r, b] of s.b) c.cell(q, r).b = b; return c; }
}
