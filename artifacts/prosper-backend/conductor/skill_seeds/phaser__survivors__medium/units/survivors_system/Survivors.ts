// Auto-fire survivor arena rules, pure (no Phaser) so a bot can play whole runs headless. Enemies stream in from the edges and the hero shoots the
// nearest one on its own; killing drops XP gems, and every level pauses the game for a pick of one of three upgrades. Survive the clock to win.
export const W = 960, H = 540, PR = 12;
export type EKind = 'grunt' | 'fast' | 'tank';
export interface Enemy { id: number; kind: EKind; x: number; y: number; hp: number; maxHp: number; speed: number; dmg: number; r: number; xp: number; flash: number }
export interface Shot { x: number; y: number; vx: number; vy: number; dmg: number; pierce: number; life: number; hit: Set<number> }
export interface Gem { x: number; y: number; xp: number }
export type UpgradeId = 'damage' | 'rate' | 'multi' | 'speed' | 'vigor' | 'magnet' | 'pierce' | 'regen';
export interface Upgrade { id: UpgradeId; name: string; text: string }
export const UPGRADES: Upgrade[] = [
  { id: 'damage', name: 'Heavier rounds', text: '+30% damage' }, { id: 'rate', name: 'Rapid fire', text: '+20% fire rate' },
  { id: 'multi', name: 'Extra barrel', text: '+1 projectile (max 5)' }, { id: 'speed', name: 'Light boots', text: '+12% move speed' },
  { id: 'vigor', name: 'Vigor', text: '+30 max health and heal 30' }, { id: 'magnet', name: 'Magnet', text: '+60% pickup range' },
  { id: 'pierce', name: 'Piercing', text: 'shots go through +1 enemy' }, { id: 'regen', name: 'Regeneration', text: '+0.8 health per second' },
];
export type Ev = [string, any?];
export interface SurvivorsOpts { seed?: number; speed?: number; minutes?: number; hp?: number }
const KINDS: Record<EKind, { hp: number; speed: number; dmg: number; r: number; xp: number }> = {
  grunt: { hp: 14, speed: 62, dmg: 7, r: 12, xp: 1 }, fast: { hp: 9, speed: 118, dmg: 5, r: 9, xp: 2 }, tank: { hp: 55, speed: 42, dmg: 13, r: 19, xp: 5 },
};

export class Survivors {
  t = 0; px = W / 2; py = H / 2; ix = 0; iy = 0; hp: number; maxHp: number; level = 1; xp = 0; kills = 0; invuln = 0;
  enemies: Enemy[] = []; shots: Shot[] = []; gems: Gem[] = []; pending: Upgrade[] | null = null; over = false; won = false; events: Ev[] = [];
  dmg = 10; cd = 0.5; shots_n = 1; pierce = 0; spd = 215; magnet = 70; regen = 0; taken: UpgradeId[] = [];
  readonly mult: number; readonly duration: number;
  private r: number; private cool = 0; private spawn = 1.2; private nextId = 1; private hurtT = 0;
  constructor(o: SurvivorsOpts = {}) {
    this.r = (o.seed ?? 1) >>> 0 || 1; this.mult = o.speed ?? 1; this.duration = (o.minutes ?? 4) * 60; this.hp = this.maxHp = o.hp ?? 100;
  }
  private rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) >>> 0; return this.r / 4294967296; }
  get xpNext() { return Math.round(4 + this.level * 2.6); }
  get remaining() { return Math.max(0, this.duration - this.t); }
  get dps() { return this.dmg * this.shots_n / this.cd; }
  move(dx: number, dy: number) { const l = Math.hypot(dx, dy); this.ix = l > 1 ? dx / l : dx; this.iy = l > 1 ? dy / l : dy; }
  get paused() { return !!this.pending; }

  pick(i: number): boolean {
    const u = this.pending?.[i]; if (!u) return false;
    switch (u.id) {
      case 'damage': this.dmg *= 1.3; break; case 'rate': this.cd *= 0.83; break; case 'multi': this.shots_n = Math.min(5, this.shots_n + 1); break;
      case 'speed': this.spd *= 1.12; break; case 'vigor': this.maxHp += 30; this.hp = Math.min(this.maxHp, this.hp + 30); break;
      case 'magnet': this.magnet *= 1.6; break; case 'pierce': this.pierce++; break; case 'regen': this.regen += 0.8; break;
    }
    this.taken.push(u.id); this.pending = null; this.events.push(['picked', u.id]); return true;
  }
  /** Three different upgrades, never offering a maxed multi-shot. */
  private offer(): Upgrade[] {
    const pool = UPGRADES.filter((u) => !(u.id === 'multi' && this.shots_n >= 5)), out: Upgrade[] = [];
    while (out.length < 3 && pool.length) out.push(pool.splice(Math.floor(this.rnd() * pool.length), 1)[0]);
    return out;
  }

  step(dt: number) {
    if (this.over || this.won || this.pending) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 90))), h = dt / n;
    for (let i = 0; i < n && !this.over && !this.won && !this.pending; i++) this.sub(h);
  }
  private sub(dt: number) {
    this.t += dt; this.invuln = Math.max(0, this.invuln - dt); this.hurtT = Math.max(0, this.hurtT - dt);
    this.px = Math.max(PR, Math.min(W - PR, this.px + this.ix * this.spd * dt)); this.py = Math.max(PR, Math.min(H - PR, this.py + this.iy * this.spd * dt));
    if (this.regen) this.hp = Math.min(this.maxHp, this.hp + this.regen * dt);
    this.spawning(dt); this.moveEnemies(dt); this.shooting(dt); this.hitting(); this.collecting(dt); this.contact();
    if (this.hp <= 0) { this.over = true; this.events.push(['over']); }
    else if (this.t >= this.duration) { this.won = true; this.events.push(['win']); }
  }
  private spawning(dt: number) {
    this.spawn -= dt; if (this.spawn > 0) return;
    const t = this.t, per = 1 + Math.floor(t / 65), kinds: EKind[] = ['grunt']; if (t > 25) kinds.push('fast', 'grunt'); if (t > 90) kinds.push('tank');
    this.spawn = Math.max(0.16, 0.95 - t * 0.0032);          // the pace does not change with difficulty: easy only softens each enemy
    for (let i = 0; i < per && this.enemies.length < 260; i++) {
      const kind = kinds[Math.floor(this.rnd() * kinds.length)], k = KINDS[kind], side = Math.floor(this.rnd() * 4), u = this.rnd();
      const x = side === 0 ? -20 : side === 1 ? W + 20 : u * W, y = side === 2 ? -20 : side === 3 ? H + 20 : u * H;
      const hp = k.hp * (1 + t / 110) * this.mult;
      this.enemies.push({ id: this.nextId++, kind, x, y, hp, maxHp: hp, speed: k.speed * (0.92 + this.rnd() * 0.16) * (0.85 + this.mult * 0.15), dmg: k.dmg * this.mult, r: k.r, xp: k.xp, flash: 0 });
    }
  }
  private moveEnemies(dt: number) {
    for (const e of this.enemies) {
      const dx = this.px - e.x, dy = this.py - e.y, d = Math.hypot(dx, dy) || 1; e.x += (dx / d) * e.speed * dt; e.y += (dy / d) * e.speed * dt; e.flash = Math.max(0, e.flash - dt);
    }
    // soft separation so a crowd spreads out instead of stacking on one point
    const es = this.enemies;
    for (let i = 0; i < es.length; i++) for (let j = i + 1; j < es.length; j++) {
      const a = es[i], b = es[j], dx = b.x - a.x, dy = b.y - a.y, m = a.r + b.r - 4;
      if (Math.abs(dx) > m || Math.abs(dy) > m) continue; const d = Math.hypot(dx, dy); if (d >= m || d === 0) continue;
      const push = (m - d) * 6 * dt / d; a.x -= dx * push; a.y -= dy * push; b.x += dx * push; b.y += dy * push;
    }
  }
  private nearest(max = 460) {
    let best: Enemy | null = null, bd = max * max;
    for (const e of this.enemies) { const d = (e.x - this.px) ** 2 + (e.y - this.py) ** 2; if (d < bd) { bd = d; best = e; } }
    return best;
  }
  private shooting(dt: number) {
    this.cool -= dt; if (this.cool > 0) return;
    const t = this.nearest(); if (!t) return;
    this.cool = this.cd; const base = Math.atan2(t.y - this.py, t.x - this.px), n = this.shots_n, spread = 0.16;
    for (let i = 0; i < n; i++) { const a = base + (i - (n - 1) / 2) * spread; this.shots.push({ x: this.px, y: this.py, vx: Math.cos(a) * 560, vy: Math.sin(a) * 560, dmg: this.dmg, pierce: this.pierce, life: 0.9, hit: new Set() }); }
    this.events.push(['shoot']);
  }
  private hitting() {
    for (const s of this.shots) {
      const px0 = s.x, py0 = s.y; s.x += s.vx / 90; s.y += s.vy / 90; s.life -= 1 / 90;
      for (const e of this.enemies) {
        if (e.hp <= 0 || s.hit.has(e.id)) continue;
        // segment-vs-circle so a fast shot cannot skip a small enemy
        const sx = s.x - px0, sy = s.y - py0, l2 = sx * sx + sy * sy || 1, t = Math.max(0, Math.min(1, ((e.x - px0) * sx + (e.y - py0) * sy) / l2)), cx = px0 + sx * t - e.x, cy = py0 + sy * t - e.y;
        if (cx * cx + cy * cy > (e.r + 4) ** 2) continue;
        s.hit.add(e.id); e.hp -= s.dmg; e.flash = 0.08; this.events.push(['hit', e]);
        if (e.hp <= 0) this.kill(e);
        if (s.pierce-- <= 0) { s.life = 0; break; }
      }
    }
    this.shots = this.shots.filter((s) => s.life > 0 && s.x > -40 && s.x < W + 40 && s.y > -40 && s.y < H + 40);
    this.enemies = this.enemies.filter((e) => e.hp > 0);
  }
  private kill(e: Enemy) { this.kills++; this.gems.push({ x: e.x, y: e.y, xp: e.xp }); this.events.push(['kill', e]); }
  private collecting(dt: number) {
    for (const g of this.gems) {
      const dx = this.px - g.x, dy = this.py - g.y, d = Math.hypot(dx, dy);
      if (d < this.magnet) { const v = 320 * dt; g.x += (dx / (d || 1)) * v; g.y += (dy / (d || 1)) * v; }
      if (d < PR + 6) { this.xp += g.xp; g.xp = 0; }
    }
    if (this.gems.some((g) => g.xp === 0)) { this.gems = this.gems.filter((g) => g.xp > 0); this.events.push(['gem']); }
    while (this.xp >= this.xpNext && !this.pending) { this.xp -= this.xpNext; this.level++; this.pending = this.offer(); this.events.push(['level', this.level]); }
  }
  private contact() {
    if (this.invuln > 0) return;
    for (const e of this.enemies) if ((e.x - this.px) ** 2 + (e.y - this.py) ** 2 < (e.r + PR - 3) ** 2) { this.hp -= e.dmg; this.invuln = 0.45; this.hurtT = 0.2; this.events.push(['hurt', e.dmg]); break; }
  }
  get hurting() { return this.hurtT > 0; }
}
