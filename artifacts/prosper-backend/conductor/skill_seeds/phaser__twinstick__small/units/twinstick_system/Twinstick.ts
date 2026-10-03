// Twin-stick arena rules, pure (no Phaser) so a bot can play whole runs headless. The hero moves and aims independently, holds fire, dashes through
// danger, and clears waves of chasers, shooters and dashers (a boss closes the last one). Drops: rapid fire, spread shot, shield, health.
export const W = 960, H = 540, PR = 12;
export type EKind = 'chaser' | 'shooter' | 'dasher' | 'boss';
export interface Enemy { id: number; kind: EKind; x: number; y: number; vx: number; vy: number; hp: number; maxHp: number; speed: number; dmg: number; r: number; cool: number; state: number; flash: number }
export interface Bolt { x: number; y: number; vx: number; vy: number; dmg: number; life: number; enemy: boolean; r: number }
export type PowerKind = 'rapid' | 'spread' | 'shield' | 'health';
export interface Drop { x: number; y: number; kind: PowerKind; life: number }
export type Ev = [string, any?];
export interface TwinOpts { seed?: number; waves?: number; speed?: number; hp?: number }
const BASE: Record<EKind, { hp: number; speed: number; dmg: number; r: number }> = {
  chaser: { hp: 20, speed: 92, dmg: 10, r: 12 }, shooter: { hp: 26, speed: 52, dmg: 8, r: 13 }, dasher: { hp: 16, speed: 70, dmg: 14, r: 11 }, boss: { hp: 650, speed: 48, dmg: 18, r: 34 },
};

export class Twinstick {
  t = 0; px = W / 2; py = H / 2; ix = 0; iy = 0; aim = 0; firing = false; hp: number; maxHp: number; invuln = 0; dashT = 0; dashCd = 0; dx = 0; dy = 0;
  rapid = 0; spread = 0; shield = 0; wave = 0; kills = 0; breakT = 1.5; over = false; won = false; events: Ev[] = [];
  enemies: Enemy[] = []; bolts: Bolt[] = []; drops: Drop[] = []; queue: EKind[] = [];
  readonly mult: number; readonly waves: number;
  private r: number; private cool = 0; private spawnT = 0; private nextId = 1;
  constructor(o: TwinOpts = {}) { this.r = (o.seed ?? 1) >>> 0 || 1; this.mult = o.speed ?? 1; this.waves = Math.max(1, o.waves ?? 6); this.hp = this.maxHp = o.hp ?? 100; }
  private rnd() { this.r = (Math.imul(this.r, 1664525) + 1013904223) >>> 0; return this.r / 4294967296; }
  get dashing() { return this.dashT > 0; }
  get alive() { return this.enemies.length + this.queue.length; }
  move(x: number, y: number) { const l = Math.hypot(x, y); this.ix = l > 1 ? x / l : x; this.iy = l > 1 ? y / l : y; }
  aimAt(x: number, y: number) { this.aim = Math.atan2(y - this.py, x - this.px); }
  fire(b: boolean) { this.firing = b; }
  dash(): boolean {
    if (this.dashCd > 0 || this.dashT > 0 || this.over || this.won) return false;
    const l = Math.hypot(this.ix, this.iy); this.dx = l ? this.ix / l : Math.cos(this.aim); this.dy = l ? this.iy / l : Math.sin(this.aim);
    this.dashT = 0.2; this.dashCd = 1.1; this.invuln = Math.max(this.invuln, 0.28); this.events.push(['dash']); return true;
  }

  step(dt: number) {
    if (this.over || this.won) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 90))), h = dt / n;
    for (let i = 0; i < n && !this.over && !this.won; i++) this.sub(h);
  }
  private sub(dt: number) {
    this.t += dt; this.invuln = Math.max(0, this.invuln - dt); this.dashCd = Math.max(0, this.dashCd - dt);
    this.rapid = Math.max(0, this.rapid - dt); this.spread = Math.max(0, this.spread - dt); this.shield = Math.max(0, this.shield - dt);
    const sp = this.dashT > 0 ? 640 : 230, vx = this.dashT > 0 ? this.dx : this.ix, vy = this.dashT > 0 ? this.dy : this.iy; this.dashT = Math.max(0, this.dashT - dt);
    this.px = Math.max(PR, Math.min(W - PR, this.px + vx * sp * dt)); this.py = Math.max(PR, Math.min(H - PR, this.py + vy * sp * dt));
    this.waveLogic(dt); this.enemyAI(dt); this.shooting(dt); this.boltsStep(dt); this.dropsStep(dt); this.contact();
    if (this.hp <= 0) { this.over = true; this.events.push(['over']); }
  }

  private waveLogic(dt: number) {
    if (this.queue.length) { this.spawnT -= dt; if (this.spawnT <= 0) { this.spawnT = 0.45 / this.mult; this.spawnOne(this.queue.shift()!); } return; }
    if (this.enemies.length) return;
    if (this.wave >= this.waves) { this.won = true; this.events.push(['win']); return; }
    this.breakT -= dt; if (this.breakT > 0) return;
    this.wave++; this.breakT = 2.2; this.events.push(['wave', this.wave]);
    const w = this.wave, q: EKind[] = [];
    if (w === this.waves && w >= 3) q.push('boss');
    for (let i = 0; i < 5 + w * 2; i++) q.push('chaser');
    for (let i = 0; i < Math.floor(w * 0.9); i++) q.push('shooter');
    for (let i = 0; i < Math.max(0, w - 2); i++) q.push('dasher');
    for (let i = q.length - 1; i > 0; i--) { const j = Math.floor(this.rnd() * (i + 1)); [q[i], q[j]] = [q[j], q[i]]; }
    this.queue = q; this.spawnT = 0.3;
  }
  private spawnOne(kind: EKind) {
    const b = BASE[kind], side = Math.floor(this.rnd() * 4), u = this.rnd();
    const x = side === 0 ? -20 : side === 1 ? W + 20 : u * W, y = side === 2 ? -20 : side === 3 ? H + 20 : u * H;
    const hp = b.hp * (1 + this.wave * 0.06) * this.mult;
    this.enemies.push({ id: this.nextId++, kind, x, y, vx: 0, vy: 0, hp, maxHp: hp, speed: b.speed * (0.9 + this.rnd() * 0.2) * (0.85 + this.mult * 0.15), dmg: b.dmg * this.mult, r: b.r, cool: 1 + this.rnd(), state: 0, flash: 0 });
  }
  private enemyAI(dt: number) {
    for (const e of this.enemies) {
      e.flash = Math.max(0, e.flash - dt); e.cool -= dt;
      const dx = this.px - e.x, dy = this.py - e.y, d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d;
      if (e.kind === 'chaser') { e.x += ux * e.speed * dt; e.y += uy * e.speed * dt; }
      else if (e.kind === 'shooter') {
        const want = d > 300 ? 1 : d < 200 ? -1 : 0; e.x += ux * e.speed * want * dt; e.y += uy * e.speed * want * dt; e.x += -uy * 24 * dt; e.y += ux * 24 * dt;
        if (e.cool <= 0 && d < 560) { e.cool = (1.7 + this.rnd() * 0.5) / this.mult; this.bolts.push({ x: e.x, y: e.y, vx: ux * 230, vy: uy * 230, dmg: e.dmg, life: 4, enemy: true, r: 5 }); this.events.push(['eshoot']); }
      } else if (e.kind === 'dasher') {
        if (e.state === 0) { e.x += ux * e.speed * dt; e.y += uy * e.speed * dt; if (e.cool <= 0 && d < 330) { e.state = 1; e.cool = 0.65; e.vx = ux; e.vy = uy; } }      // wind up, aimed where you stood
        else if (e.state === 1) { if (e.cool <= 0) { e.state = 2; e.cool = 0.5; } }
        else { e.x += e.vx * 420 * dt; e.y += e.vy * 420 * dt; if (e.cool <= 0) { e.state = 0; e.cool = 1.6 + this.rnd(); } }
      } else {                                                                                  // boss: walks in, rings of bolts, calls chasers
        e.x += ux * e.speed * dt; e.y += uy * e.speed * dt;
        if (e.cool <= 0) { e.cool = 2.2 / this.mult; e.state++; const n = 14, off = this.rnd() * 6.28; for (let i = 0; i < n; i++) { const a = off + (i / n) * 6.283; this.bolts.push({ x: e.x, y: e.y, vx: Math.cos(a) * 200, vy: Math.sin(a) * 200, dmg: 9 * this.mult, life: 5, enemy: true, r: 5 }); } if (e.state % 2 === 0) { this.queue.push('chaser', 'chaser', 'chaser'); } this.events.push(['burst']); }
      }
      e.x = Math.max(-60, Math.min(W + 60, e.x)); e.y = Math.max(-60, Math.min(H + 60, e.y));
    }
    const es = this.enemies;                                                                       // soft separation
    for (let i = 0; i < es.length; i++) for (let j = i + 1; j < es.length; j++) {
      const a = es[i], b = es[j], dx = b.x - a.x, dy = b.y - a.y, m = a.r + b.r - 3; if (Math.abs(dx) > m || Math.abs(dy) > m) continue; const d = Math.hypot(dx, dy); if (d >= m || d === 0) continue;
      const push = (m - d) * 5 * dt / d; if (a.kind !== 'boss') { a.x -= dx * push; a.y -= dy * push; } if (b.kind !== 'boss') { b.x += dx * push; b.y += dy * push; }
    }
  }
  private shooting(dt: number) {
    this.cool -= dt; if (!this.firing || this.cool > 0) return;
    this.cool = this.rapid > 0 ? 0.075 : 0.15; const n = this.spread > 0 ? 3 : 1;
    for (let i = 0; i < n; i++) { const a = this.aim + (i - (n - 1) / 2) * 0.2 + (this.rnd() - 0.5) * 0.04; this.bolts.push({ x: this.px, y: this.py, vx: Math.cos(a) * 720, vy: Math.sin(a) * 720, dmg: 9, life: 0.85, enemy: false, r: 4 }); }
    this.events.push(['shoot']);
  }
  private boltsStep(dt: number) {
    for (const b of this.bolts) {
      const x0 = b.x, y0 = b.y; b.x += b.vx * dt; b.y += b.vy * dt; b.life -= dt;
      if (b.enemy) { if (this.invuln <= 0 && (b.x - this.px) ** 2 + (b.y - this.py) ** 2 < (PR + b.r - 2) ** 2) { b.life = 0; this.hurt(b.dmg); } continue; }
      for (const e of this.enemies) {
        if (e.hp <= 0) continue;
        const sx = b.x - x0, sy = b.y - y0, l2 = sx * sx + sy * sy || 1, t = Math.max(0, Math.min(1, ((e.x - x0) * sx + (e.y - y0) * sy) / l2)), cx = x0 + sx * t - e.x, cy = y0 + sy * t - e.y;
        if (cx * cx + cy * cy > (e.r + b.r) ** 2) continue;
        b.life = 0; e.hp -= b.dmg; e.flash = 0.08; this.events.push(['hit', e]); if (e.hp <= 0) this.kill(e); break;
      }
    }
    this.bolts = this.bolts.filter((b) => b.life > 0 && b.x > -30 && b.x < W + 30 && b.y > -30 && b.y < H + 30);
    this.enemies = this.enemies.filter((e) => e.hp > 0);
  }
  private kill(e: Enemy) {
    this.kills++; this.events.push(['kill', e]);
    const roll = this.rnd(); if (e.kind === 'boss' || roll < 0.2) this.drops.push({ x: e.x, y: e.y, kind: (['rapid', 'spread', 'shield', 'health'] as PowerKind[])[Math.floor(this.rnd() * 4)], life: 10 });
  }
  private dropsStep(dt: number) {
    for (const d of this.drops) {
      d.life -= dt; if ((d.x - this.px) ** 2 + (d.y - this.py) ** 2 > (PR + 14) ** 2) continue;
      d.life = 0; this.events.push(['pickup', d.kind]);
      if (d.kind === 'rapid') this.rapid = 9; else if (d.kind === 'spread') this.spread = 9; else if (d.kind === 'shield') this.shield = 10; else this.hp = Math.min(this.maxHp, this.hp + 25);
    }
    this.drops = this.drops.filter((d) => d.life > 0);
  }
  private hurt(dmg: number) {
    if (this.shield > 0) { this.shield = 0; this.invuln = 0.6; this.events.push(['block']); return; }
    this.hp -= dmg; this.invuln = 0.55; this.events.push(['hurt', dmg]);
  }
  private contact() {
    if (this.invuln > 0) return;
    for (const e of this.enemies) {
      const hot = e.kind !== 'dasher' || e.state === 2 || (e.x - this.px) ** 2 + (e.y - this.py) ** 2 < (e.r + PR) ** 2;
      if (hot && (e.x - this.px) ** 2 + (e.y - this.py) ** 2 < (e.r + PR - 3) ** 2) { this.hurt(e.dmg); break; }
    }
  }
}
