// The economy as pure code: buildings with growing costs, multiplier upgrades, click power, golden coins and the
// expansion (prestige). No Phaser here, so the pacing is tested by simulation.
export interface BuildingDef { id: string; name: string; base: number; income: number; blurb: string }
export const BUILDINGS: BuildingDef[] = [
  { id: 'bakery', name: 'Bakery', base: 15, income: 0.4, blurb: 'Warm bread, steady coins' },
  { id: 'farm', name: 'Farm', base: 110, income: 2.4, blurb: 'Wheat, eggs and honey' },
  { id: 'mill', name: 'Mill', base: 650, income: 14, blurb: 'Grinds the harvest' },
  { id: 'tavern', name: 'Tavern', base: 3800, income: 80, blurb: 'Travellers pay well' },
  { id: 'smithy', name: 'Smithy', base: 22000, income: 450, blurb: 'Tools for the whole valley' },
  { id: 'market', name: 'Market', base: 130000, income: 2700, blurb: 'Traders from far away' },
  { id: 'castle', name: 'Castle', base: 900000, income: 16000, blurb: 'A crown for the valley' },
];

export interface UpgradeDef { id: string; name: string; cost: number; target: string; mult?: number; click?: number; need: number; blurb: string }
export const UPGRADES: UpgradeDef[] = [
  { id: 'c1', name: 'Sturdy Boots', cost: 60, target: 'click', click: 1, need: 0, blurb: '+1 coin per click' },
  { id: 'c2', name: 'Good Tools', cost: 900, target: 'click', click: 8, need: 0, blurb: '+8 coins per click' },
  { id: 'c3', name: 'Master Crafts', cost: 25000, target: 'click', click: 60, need: 0, blurb: '+60 coins per click' },
  ...BUILDINGS.flatMap((b, i) => [
    { id: b.id + '1', name: `Better ${b.name}`, cost: Math.round(b.base * 12), target: b.id, mult: 2, need: 5, blurb: `${b.name} income x2` },
    { id: b.id + '2', name: `Grand ${b.name}`, cost: Math.round(b.base * 90), target: b.id, mult: 2, need: 15, blurb: `${b.name} income x2` },
    { id: b.id + '3', name: `Legendary ${b.name}`, cost: Math.round(b.base * 700), target: b.id, mult: 3, need: 30, blurb: `${b.name} income x3` },
  ]),
];

export interface Opts { goal?: number; growth?: number; click?: number }
export interface Save { coins: number; total: number; owned: Record<string, number>; upgrades: string[]; expansions: number; clicks: number; time: number }

export class Economy {
  coins = 0; total = 0; owned: Record<string, number> = {}; upgrades = new Set<string>(); expansions = 0; clicks = 0; time = 0; goal: number; growth: number; baseClick: number;
  constructor(o: Opts = {}) { this.goal = o.goal ?? 5_000_000; this.growth = o.growth ?? 1.15; this.baseClick = o.click ?? 1; for (const b of BUILDINGS) this.owned[b.id] = 0; }

  get bonus() { return 1 + 0.25 * this.expansions; }                                  // permanent bonus from expansions
  cost(id: string, n = 1) { const b = BUILDINGS.find((x) => x.id === id)!; const have = this.owned[id]; let c = 0; for (let i = 0; i < n; i++) c += b.base * Math.pow(this.growth, have + i); return Math.ceil(c); }
  mult(id: string) { let m = 1; for (const u of this.upgrades) { const d = UPGRADES.find((x) => x.id === u)!; if (d.target === id && d.mult) m *= d.mult; } return m; }
  rate(id: string) { const b = BUILDINGS.find((x) => x.id === id)!; return b.income * this.mult(id) * this.bonus; }
  get income() { return BUILDINGS.reduce((s, b) => s + this.owned[b.id] * this.rate(b.id), 0); }
  get clickValue() { let v = this.baseClick; for (const u of this.upgrades) { const d = UPGRADES.find((x) => x.id === u)!; if (d.click) v += d.click; } return Math.round(v * this.bonus + this.income * 0.01); }
  canBuy(id: string) { return this.coins >= this.cost(id); }
  buy(id: string): boolean { const c = this.cost(id); if (this.coins < c) return false; this.coins -= c; this.owned[id]++; return true; }
  available(): UpgradeDef[] { return UPGRADES.filter((u) => !this.upgrades.has(u.id) && (u.target === 'click' || this.owned[u.target] >= u.need)); }
  canUpgrade(id: string) { const u = UPGRADES.find((x) => x.id === id)!; return !this.upgrades.has(id) && this.coins >= u.cost && (u.target === 'click' || this.owned[u.target] >= u.need); }
  upgrade(id: string): boolean { if (!this.canUpgrade(id)) return false; this.coins -= UPGRADES.find((x) => x.id === id)!.cost; this.upgrades.add(id); return true; }
  earn(n: number) { this.coins += n; this.total += n; }
  tick(dt: number) { this.time += dt; this.earn(this.income * dt); }
  click(): number { const v = this.clickValue; this.earn(v); this.clicks++; return v; }
  golden(): number { const v = Math.max(50, Math.round(this.income * 40)); this.earn(v); return v; }
  get won() { return this.total >= this.goal; }
  // expansion: reset the town, keep a permanent bonus. Worth it once the town has earned a lot.
  get expansionReady() { return this.total >= 25_000 * Math.pow(6, this.expansions); }
  expand(): boolean { if (!this.expansionReady) return false; this.expansions++; const keep = this.expansions; const t = this.total; Object.assign(this, { coins: 0, upgrades: new Set<string>(), clicks: 0 }); for (const b of BUILDINGS) this.owned[b.id] = 0; this.expansions = keep; this.total = t; return true; }
  save(): Save { return { coins: this.coins, total: this.total, owned: { ...this.owned }, upgrades: [...this.upgrades], expansions: this.expansions, clicks: this.clicks, time: this.time }; }
  load(s: Partial<Save>) { if (!s) return; this.coins = s.coins || 0; this.total = s.total || 0; this.owned = { ...this.owned, ...(s.owned || {}) }; this.upgrades = new Set(s.upgrades || []); this.expansions = s.expansions || 0; this.clicks = s.clicks || 0; this.time = s.time || 0; }
}

export const fmt = (n: number) => {
  if (n < 1000) return n < 10 && n % 1 ? n.toFixed(1) : String(Math.floor(n));
  const u = ['K', 'M', 'B', 'T']; let i = -1; while (n >= 1000 && i < u.length - 1) { n /= 1000; i++; }
  return (n < 10 ? n.toFixed(2) : n < 100 ? n.toFixed(1) : Math.floor(n)) + u[i];
};
