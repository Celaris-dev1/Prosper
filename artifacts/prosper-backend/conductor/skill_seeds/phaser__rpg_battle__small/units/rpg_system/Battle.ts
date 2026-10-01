// Battle rules and run state. Pure TypeScript (no Phaser): the scenes only draw what this module reports, and the
// headless sim in tests plays whole runs against it.
import { Stats, SkillId, SKILLS, HEROES, ENEMIES, ENCOUNTERS, XP_FOR, DIFFICULTY, HeroDef, EnemyDef, BLESSINGS } from './Data';

export type Rng = () => number;
export const mulberry = (seed: number): Rng => () => { seed |= 0; seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };

export interface Unit {
  uid: number; id: string; name: string; side: 'party' | 'enemy'; tile: number; level: number; xp: number;
  max: Stats; hp: number; mp: number; guard: boolean; burn: number; skills: SkillId[]; resistPhys: number; boss: boolean; scale: number;
  intent?: SkillId; actions: number; def_?: HeroDef | EnemyDef;
}
export type Ev =
  | { type: 'text'; text: string }
  | { type: 'hit'; src: Unit; dst: Unit; amount: number; crit: boolean; skill: SkillId }
  | { type: 'heal'; src: Unit; dst: Unit; amount: number }
  | { type: 'burn'; dst: Unit; amount: number }
  | { type: 'guard'; src: Unit }
  | { type: 'down'; dst: Unit }
  | { type: 'levelup'; dst: Unit; level: number }
  | { type: 'item'; src: Unit; dst: Unit; amount: number };

let uid = 1;
const clampi = (v: number) => Math.max(0, Math.round(v));

export function makeHero(d: HeroDef, level = 1): Unit {
  const u: Unit = { uid: uid++, id: d.id, name: d.name, side: 'party', tile: d.tile, level: 1, xp: 0, max: { ...d.base }, hp: d.base.hp, mp: d.base.mp, guard: false, burn: 0, skills: [...d.skills], resistPhys: 0, boss: false, scale: 1, actions: 0, def_: d };
  while (u.level < level) levelUp(u, d);
  return u;
}
export function makeEnemy(d: EnemyDef, diff: { hp: number; atk: number }, depth: number): Unit {
  const k = 1 + depth * 0.07, max: Stats = { hp: clampi(d.base.hp * diff.hp * k), mp: 0, atk: clampi(d.base.atk * diff.atk * k), mag: clampi(d.base.mag * diff.atk * k), def: d.base.def, spd: d.base.spd };
  const u: Unit = { uid: uid++, id: d.id, name: d.name, side: 'enemy', tile: d.tile, level: 1, xp: d.xp, max, hp: max.hp, mp: 0, guard: false, burn: 0, skills: [...d.skills], resistPhys: d.resistPhys || 0, boss: !!d.boss, scale: d.scale || 1, actions: 0, def_: d };
  return u;
}
function levelUp(u: Unit, d: HeroDef) {
  u.level++; for (const k of Object.keys(d.grow) as (keyof Stats)[]) u.max[k] += d.grow[k];
  u.hp = Math.min(u.max.hp, u.hp + d.grow.hp); u.mp = Math.min(u.max.mp, u.mp + d.grow.mp);
}

export class Battle {
  party: Unit[]; enemies: Unit[]; potions: number; round = 0; queue: Unit[] = []; current: Unit | null = null; events: Ev[] = []; over: 'win' | 'lose' | null = null; xpGained = 0;
  constructor(public run: Run, enemyIds: string[], public rng: Rng) {
    this.party = run.party; this.potions = run.potions;
    const diff = DIFFICULTY[run.difficulty] || DIFFICULTY.normal, shortRun = run.total / ENCOUNTERS.length;       // a short run meets its boss earlier, so the boss is softer
    this.enemies = enemyIds.map((id) => { const soft = ENEMIES[id].boss && shortRun < 1 ? 0.6 + 0.4 * shortRun : 1; return makeEnemy(ENEMIES[id], { hp: diff.hp * soft, atk: diff.atk * soft }, run.encounter); });
    for (const p of this.party) { p.guard = false; p.burn = 0; }
    for (const e of this.enemies) this.pickIntent(e);
    this.nextRound();
  }
  get all() { return [...this.party, ...this.enemies]; }
  alive(side: 'party' | 'enemy') { return (side === 'party' ? this.party : this.enemies).filter((u) => u.hp > 0); }
  private nextRound() {
    this.round++; this.queue = this.all.filter((u) => u.hp > 0).sort((a, b) => b.max.spd - a.max.spd + (this.rng() - 0.5) * 0.4);
  }
  // advance to the next living actor; burn ticks as its turn starts. Returns it, or null when the battle ended.
  next(): Unit | null {
    for (;;) {
      if (this.checkOver()) return null;
      if (!this.queue.length) this.nextRound();
      const u = this.queue.shift()!; if (u.hp <= 0) continue;
      u.guard = false;
      if (u.burn > 0) { u.burn--; const d = 5 + this.round; this.damageRaw(u, d); this.events.push({ type: 'burn', dst: u, amount: d }); if (u.hp <= 0) continue; }
      this.current = u; return u;
    }
  }
  private checkOver(): boolean {
    if (!this.alive('enemy').length) { this.over = 'win'; return true; }
    if (!this.alive('party').length) { this.over = 'lose'; return true; }
    return false;
  }
  private damageRaw(u: Unit, d: number) { u.hp = Math.max(0, u.hp - d); if (u.hp <= 0) { u.burn = 0; this.events.push({ type: 'down', dst: u }); } }

  private strike(src: Unit, dst: Unit, skillId: SkillId, scale = 1) {
    const s = SKILLS[skillId], atk = src.max[s.stat] * s.power * scale;
    let dmg = s.stat === 'atk' ? atk * 1.15 - dst.max.def * 0.6 : atk - dst.max.def * (skillId === 'smite' ? 0.15 : 0.3);
    if (s.stat === 'atk' && dst.resistPhys) dmg *= 1 - dst.resistPhys;
    dmg *= 0.9 + this.rng() * 0.2; const crit = this.rng() < 0.08; if (crit) dmg *= 1.5;
    if (dst.guard) dmg *= 0.5;
    dmg = Math.max(1, Math.round(dmg)); this.damageRaw(dst, dmg);
    this.events.push({ type: 'hit', src, dst, amount: dmg, crit, skill: skillId });
    if (s.effect === 'burn' && dst.hp > 0) dst.burn = 3;
    if (s.effect === 'drain') { const h = Math.round(dmg * 0.5); src.hp = Math.min(src.max.hp, src.hp + h); this.events.push({ type: 'heal', src, dst: src, amount: h }); }
  }

  // Hero command. `target` is needed for single-target skills; allies for heal. Returns false when the command cannot be used.
  heroAct(skill: SkillId | 'item', target?: Unit): boolean {
    const u = this.current; if (!u || u.side !== 'party' || this.over) return false;
    if (skill === 'item') {
      if (this.potions <= 0 || !target || target.hp <= 0 || target.side !== 'party') return false;
      this.potions--; this.run.potions = this.potions; const h = Math.min(target.max.hp - target.hp, 55); target.hp += h; this.events.push({ type: 'item', src: u, dst: target, amount: h }); return this.end();
    }
    const s = SKILLS[skill]; if (!u.skills.includes(skill) && skill !== 'guard') return false;
    if (u.mp < s.mp) return false;
    if (s.target === 'enemy' && (!target || target.hp <= 0 || target.side !== 'enemy')) return false;
    if (s.target === 'ally' && (!target || target.hp <= 0 || target.side !== 'party')) return false;
    u.mp -= s.mp;
    if (s.effect === 'guard') { u.guard = true; u.mp = Math.min(u.max.mp, u.mp + Math.round(u.max.mp * 0.12) + 2); this.events.push({ type: 'guard', src: u }); }
    else if (s.effect === 'heal') { const h = Math.min(target!.max.hp - target!.hp, Math.round(u.max.mag * s.power + 8)); target!.hp += h; this.events.push({ type: 'heal', src: u, dst: target!, amount: h }); }
    else if (s.target === 'allEnemies') for (const e of this.alive('enemy')) this.strike(u, e, skill);
    else this.strike(u, target!, skill);
    return this.end();
  }
  // the usual 'attack' = the hero's first skill
  attackSkill(u: Unit): SkillId { return u.skills[0]; }

  pickIntent(e: Unit) {
    const sk = e.skills;
    if (e.boss) e.intent = sk[e.actions % sk.length]; else e.intent = sk[Math.floor(this.rng() * sk.length)];
  }
  enemyAct(): boolean {
    const e = this.current; if (!e || e.side !== 'enemy' || this.over) return false;
    const skill = e.intent || e.skills[0], s = SKILLS[skill], living = this.alive('party');
    e.actions++;
    if (s.effect === 'guard') { e.guard = true; this.events.push({ type: 'guard', src: e }); }
    else if (s.target === 'allEnemies') for (const p of living) this.strike(e, p, skill);
    else {
      // go for the weakest hero most of the time, anyone otherwise
      const t = this.rng() < 0.55 ? living.slice().sort((a, b) => a.hp / a.max.hp - b.hp / b.max.hp)[0] : living[Math.floor(this.rng() * living.length)];
      this.strike(e, t, skill);
    }
    this.pickIntent(e); return this.end();
  }
  private end(): boolean { this.current = null; this.checkOver(); return true; }

  // victory: split xp, level up. Returns the level-up events.
  award(): Ev[] {
    const out: Ev[] = []; const total = this.enemies.reduce((n, e) => n + e.xp, 0); this.xpGained = total;
    for (const p of this.party) {
      if (p.hp <= 0) continue; p.xp += total;
      while (p.xp >= XP_FOR(p.level)) { p.xp -= XP_FOR(p.level); levelUp(p, p.def_ as HeroDef); out.push({ type: 'levelup', dst: p, level: p.level }); }
    }
    return out;
  }
}

export interface RunOpts { difficulty?: string; encounters?: number; potions?: number }
export class Run {
  party: Unit[]; potions: number; encounter = 0; difficulty: string; total: number; blessings: string[] = [];
  constructor(opts: RunOpts = {}) {
    this.party = HEROES.map((h) => makeHero(h)); this.difficulty = opts.difficulty || 'normal'; this.potions = opts.potions ?? 4;
    this.total = Math.max(1, Math.min(ENCOUNTERS.length, opts.encounters ?? ENCOUNTERS.length));
  }
  get finished() { return this.encounter >= this.total; }
  // the last configured encounter is always the boss fight
  enemyIds(): string[] { return this.encounter === this.total - 1 && this.total < ENCOUNTERS.length ? ENCOUNTERS[ENCOUNTERS.length - 1] : ENCOUNTERS[this.encounter]; }
  start(rng: Rng): Battle { return new Battle(this, this.enemyIds(), rng); }
  rest() { for (const p of this.party) { if (p.hp <= 0) p.hp = Math.round(p.max.hp * 0.4); else p.hp = Math.min(p.max.hp, p.hp + Math.round(p.max.hp * 0.35)); p.mp = Math.min(p.max.mp, p.mp + Math.round(p.max.mp * 0.5)); p.guard = false; p.burn = 0; } }
  bless(id: string) {
    this.blessings.push(id);
    for (const p of this.party) {
      if (id === 'might') { p.max.atk += 3; p.max.mag += 3; } else if (id === 'vigor') { p.max.hp += 20; p.hp += 20; } else if (id === 'haste') p.max.spd += 2;
      else if (id === 'focus') { p.max.mp += 12; p.mp = p.max.mp; } else if (id === 'plate') p.max.def += 3;
    }
    if (id === 'potions') this.potions += 2;
  }
  offers(rng: Rng): string[] { const pool = BLESSINGS.map((b) => b.id); const out: string[] = []; while (out.length < 3) out.push(pool.splice(Math.floor(rng() * pool.length), 1)[0]); return out; }
}
