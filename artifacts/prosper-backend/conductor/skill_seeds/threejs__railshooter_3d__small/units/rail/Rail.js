// STAR LANCER: an on-rails space shooter as pure logic, in the ship's own frame. The ship flies forward (-z) along the
// rail at cruise speed (boost and brake change it) and steers inside a window; the world streams past (+z). Enemy
// fighters and drones fly in formation ahead and swoop past, bombers lumber and spray, turrets sit on rocks, asteroids
// drift and must be shot or dodged, rings restore shield, pickups give twin lasers or more missiles. Lasers fire from
// alternate wingtips; holding the lock button paints up to four targets in the reticle cone and releasing launches
// homing missiles; a barrel roll deflects shots. The stage ends with a mothership: four turrets, then its core.
// A bot pilot flies the stage for the attract mode and the tests.

export const R = { W: 9, H: 5.2, speed: 34, laser: 150, bullet: 40, ship: 0.8 };
export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export const KINDS = {
  fighter: { hp: 3, r: 1.0, pts: 100, fire: 1.5 },
  drone: { hp: 1, r: 0.8, pts: 50, fire: 0 },
  bomber: { hp: 10, r: 1.8, pts: 400, fire: 1.1 },
  turret: { hp: 6, r: 1.1, pts: 200, fire: 1.0 },
  rock: { hp: 3, r: 1.6, pts: 20, fire: 0 },
  ring: { hp: 0, r: 2.2, pts: 200, fire: 0 },
  pickup: { hp: 0, r: 1.0, pts: 100, fire: 0 },
  bossTurret: { hp: 16, r: 1.4, pts: 1000, fire: 0.8 },
  bossCore: { hp: 60, r: 2.4, pts: 5000, fire: 0 },
};

/** The stage script: spawns by distance flown. */
export function makeStage({ seed = 1, length = 5000, density = 1 } = {}) {
  const r = mulberry(seed), ev = [], add = (d, e) => ev.push({ d, ...e });
  const span = (a, b) => [a * length, b * length];
  // intro: rings and a few rocks
  for (let d = 200; d < length * 0.14; d += 140) add(d, { kind: 'ring', x: (r() - 0.5) * 10, y: (r() - 0.5) * 5 });
  for (let d = 300; d < length * 0.14; d += 90 / density) add(d, { kind: 'rock', x: (r() - 0.5) * 18, y: (r() - 0.5) * 9, size: 0.7 + r() * 0.8 });
  // waves: fighters in V formations, drone snakes, bombers with escorts
  const wave = (d, type) => {
    const cx = (r() - 0.5) * 8, cy = (r() - 0.5) * 4;
    if (type === 'v') for (let i = 0; i < 5; i++) add(d, { kind: 'fighter', x: cx + (i - 2) * 2.4, y: cy + Math.abs(i - 2) * 0.9, pat: 'sway', ph: i * 0.4, life: 9 + r() * 3 });
    else if (type === 'snake') for (let i = 0; i < 7; i++) add(d + i * 14, { kind: 'drone', x: cx, y: cy, pat: 'snake', ph: i * 0.55, life: 8 });
    else if (type === 'bomber') { add(d, { kind: 'bomber', x: cx * 0.5, y: cy * 0.5 + 1, pat: 'drift', life: 16 }); for (const s of [-1, 1]) add(d, { kind: 'fighter', x: cx * 0.5 + s * 4, y: cy * 0.5, pat: 'circle', ph: s > 0 ? Math.PI : 0, life: 14 }); }
    else if (type === 'cross') for (let i = 0; i < 6; i++) add(d + i * 8, { kind: 'fighter', x: (i % 2 ? 1 : -1) * 10, y: cy + (i - 2.5) * 0.6, pat: 'cross', ph: 0, life: 6 });
  };
  let [a, b] = span(0.14, 0.45); for (let d = a; d < b; d += (380 + r() * 160) / density) wave(d, ['v', 'snake', 'v', 'cross'][Math.floor(r() * 4)]);
  for (let d = a; d < b; d += 180 / density) add(d, { kind: 'rock', x: (r() - 0.5) * 20, y: (r() - 0.5) * 10, size: 0.7 + r() * 1.2 });
  add(a + (b - a) * 0.5, { kind: 'pickup', x: 0, y: 0, power: 'twin' });
  // the asteroid field with turrets on the big rocks
  [a, b] = span(0.45, 0.6);
  for (let d = a; d < b; d += 28 / density) add(d, { kind: 'rock', x: (r() - 0.5) * 22, y: (r() - 0.5) * 11, size: 0.6 + r() * 1.6 });
  for (let d = a + 80; d < b; d += 160 / density) add(d, { kind: 'turret', x: (r() - 0.5) * 14, y: -3.5 + r() * 2 });
  add(a + 60, { kind: 'ring', x: 0, y: 0 }); add(b - 60, { kind: 'pickup', x: 2, y: 1, power: 'missiles' });
  // mixed waves and bombers
  [a, b] = span(0.6, 0.86); for (let d = a; d < b; d += (340 + r() * 140) / density) wave(d, ['bomber', 'v', 'snake', 'cross', 'bomber'][Math.floor(r() * 5)]);
  for (let d = a; d < b; d += 220 / density) add(d, { kind: 'rock', x: (r() - 0.5) * 20, y: (r() - 0.5) * 10, size: 0.7 + r() * 1 });
  for (let d = a + 100; d < b; d += 300) add(d, { kind: 'ring', x: (r() - 0.5) * 8, y: (r() - 0.5) * 4 });
  add(length * 0.88, { kind: 'pickup', x: 0, y: -1, power: 'shield' });
  ev.sort((p, q) => p.d - q.d);
  return { ev, length, bossAt: length * 0.9 };
}

let nid = 1;
export class Run {
  constructor({ seed = 1, length = 5000, density = 1, shield = 100, damage = 1, bossHp = 1, speed = 1 } = {}) {
    this.stage = makeStage({ seed, length, density }); this.r = mulberry(seed * 7 + 3); this.next = 0; this.d = 0; this.t = 0; this.dmgMul = damage; this.bossHp = bossHp; this.cruise = R.speed * speed;
    this.p = { x: 0, y: 0, vx: 0, vy: 0, shield, maxShield: shield, roll: 0, rollDir: 0, rollCd: 0, boost: 1, twin: false, missiles: 0, missileCd: 0, lock: [], locking: false, gun: 0, fireCd: 0, speed: this.cruise, hitT: 0 };
    this.ents = []; this.shots = []; this.bullets = []; this.missiles = []; this.events = []; this.score = 0; this.combo = 0; this.comboT = 0; this.over = false; this.won = false; this.boss = null;
    this.stats = { fired: 0, hits: 0, kills: 0, killsBy: {}, rings: 0, damage: 0, deflects: 0, missileKills: 0, rocksHit: 0, bossDead: false };
  }
  _spawn(e) {
    const k = KINDS[e.kind], ent = { id: nid++, kind: e.kind, x: e.x, y: e.y, z: -260, hp: k.hp * (e.size ? Math.ceil(e.size * 1.5) / 1.5 : 1), r: k.r * (e.size || 1), pts: k.pts, t: 0, fireT: k.fire ? 1 + this.r() * k.fire : 0, ...e, size: e.size || 1, base: [e.x, e.y], alive: true, spin: [this.r() - 0.5, this.r() - 0.5] };
    if (e.pat) ent.z = -120;
    this.ents.push(ent); this.events.push(['spawn', ent.kind, ent.id]); return ent;
  }
  _spawnBoss() {
    const hpm = this.bossHp; const core = this._spawn({ kind: 'bossCore', x: 0, y: 1.5 }); core.hp = KINDS.bossCore.hp * hpm; core.z = -70; core.shielded = true; core.pat = 'boss';
    this.boss = { core, turrets: [], phase: 1, t: 0 };
    for (const [ox, oy] of [[-5.5, 1.8], [5.5, 1.8], [-3.2, -1.6], [3.2, -1.6]]) { const t = this._spawn({ kind: 'bossTurret', x: ox, y: 1.5 + oy }); t.hp = KINDS.bossTurret.hp * hpm; t.z = -68; t.pat = 'bossPart'; t.off = [ox, oy]; this.boss.turrets.push(t); }
    this.events.push(['boss']);
  }
  /** input: { mx, my in -1..1, fire, lock (held), roll -1|0|1 (edge), boost, brake } */
  step(dt, input = {}) {
    if (this.over) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 120))); for (let i = 0; i < n; i++) this._sub(dt / n, input, i === 0);
    this.t += dt;
  }
  _sub(h, inp, first) {
    const p = this.p, r = this.r;
    // speed: boost and brake draw on a meter that refills
    const want = inp.boost && p.boost > 0.05 ? this.cruise * 1.7 : inp.brake && p.boost > 0.05 ? this.cruise * 0.55 : this.cruise;
    if ((inp.boost || inp.brake) && p.boost > 0.05) p.boost = Math.max(0, p.boost - h * 0.4); else p.boost = Math.min(1, p.boost + h * 0.18);
    p.speed += (want - p.speed) * Math.min(1, h * 3); this.d += p.speed * h;
    // steering inside the window
    const sp = 14; p.vx += ((inp.mx || 0) * sp - p.vx) * Math.min(1, h * 7); p.vy += ((inp.my || 0) * sp - p.vy) * Math.min(1, h * 7);
    p.x = clamp(p.x + p.vx * h, -R.W, R.W); p.y = clamp(p.y + p.vy * h, -R.H, R.H); if (Math.abs(p.x) >= R.W) p.vx = 0; if (Math.abs(p.y) >= R.H) p.vy = 0;
    // barrel roll
    p.rollCd = Math.max(0, p.rollCd - h); if (first && inp.roll && p.roll <= 0 && p.rollCd <= 0) { p.roll = 0.55; p.rollDir = inp.roll; p.rollCd = 0.9; this.events.push(['roll', inp.roll]); }
    if (p.roll > 0) { p.roll -= h; p.x = clamp(p.x + p.rollDir * 2.5 * h, -R.W, R.W); }
    p.hitT = Math.max(0, p.hitT - h); this.comboT -= h; if (this.comboT <= 0) this.combo = 0;
    // lasers from alternate wingtips
    p.fireCd -= h;
    if (inp.fire && p.fireCd <= 0) {
      p.fireCd = 0.11; const guns = p.twin ? [-0.9, 0.9] : [p.gun ? 0.9 : -0.9]; p.gun ^= 1;
      for (const gx of guns) { this.shots.push({ x: p.x + gx, y: p.y - 0.1, z: -1.2, vx: p.vx * 0.15, vy: p.vy * 0.15, life: 1.0 }); this.stats.fired++; }
      this.events.push(['laser', guns.length]);
    }
    // missile lock: hold to paint targets in the cone ahead, release to launch
    p.missileCd = Math.max(0, p.missileCd - h);
    if (inp.lock && p.missileCd <= 0) {
      p.locking = true;
      if (p.lock.length < 4) for (const e of this.ents) { if (!e.alive || e.hp <= 0 || e.shielded || p.lock.includes(e) || e.kind === 'ring' || e.kind === 'pickup' || e.z > -8 || e.z < -110) continue; const dz = -e.z, off = Math.hypot(e.x - p.x, e.y - p.y); if (off < 1.5 + dz * 0.12) { p.lock.push(e); this.events.push(['lock', e.id]); if (p.lock.length >= 4) break; } }
    } else if (p.locking) {
      p.locking = false; const targets = p.lock.filter((e) => e.alive);
      if (targets.length) { for (const [i, e] of targets.entries()) this.missiles.push({ x: p.x + (i % 2 ? 0.6 : -0.6), y: p.y - 0.3, z: -0.5, vx: (i % 2 ? 6 : -6), vy: 4, vz: -10, target: e, life: 3, n: targets.length }); p.missileCd = 3.5; this.events.push(['missiles', targets.length]); }
      p.lock = [];
    }
    // spawns by distance, the boss at the end
    const ev = this.stage.ev; while (this.next < ev.length && ev[this.next].d <= this.d) this._spawn(ev[this.next++]);
    if (!this.boss && this.d >= this.stage.bossAt) this._spawnBoss();
    // entities
    for (const e of this.ents) {
      if (!e.alive) continue; e.t += h;
      if (e.pat === 'boss' || e.pat === 'bossPart') {
        const B = this.boss; B.t += h; const lx = Math.sin(B.t * 0.45) * 4, ly = Math.sin(B.t * 0.7) * 1.4 + 1.5, ahead = 62 + Math.sin(B.t * 0.3) * 6;
        if (e.pat === 'boss') { e.x = lx; e.y = ly; e.z = -ahead; } else { e.x = lx + e.off[0]; e.y = ly + e.off[1]; e.z = -ahead + 2; }
      } else if (e.pat) {
        // formation flyers hold station ahead, weave, then peel off past the ship
        const L = e.life, a0 = e.kind === 'bomber' ? 70 : 90, a1 = e.kind === 'bomber' ? 42 : 30; let ahead = e.t < 2 ? a0 - (a0 - a1) * (e.t / 2) : a1;
        if (e.t > L) ahead = a1 - (e.t - L) * (e.kind === 'drone' ? 30 : 22);
        let x = e.base[0], y = e.base[1]; const t = e.t + (e.ph || 0);
        if (e.pat === 'sway') { x += Math.sin(t * 1.3) * 3; y += Math.sin(t * 0.9) * 1.2; }
        else if (e.pat === 'snake') { x += Math.sin(t * 2.2) * 5; y += Math.cos(t * 1.7) * 2.2; }
        else if (e.pat === 'circle') { x += Math.cos(t * 1.2) * 4; y += Math.sin(t * 1.2) * 2.5; }
        else if (e.pat === 'drift') { x += Math.sin(t * 0.4) * 3; y += Math.sin(t * 0.6) * 0.8; }
        else if (e.pat === 'cross') { x = e.base[0] * (1 - Math.min(2, e.t / 2.5)); }
        e.x = x; e.y = y; e.z = -ahead;
      } else { e.z += p.speed * h; if (e.kind === 'rock') { e.x += e.spin[0] * 0.6 * h; e.y += e.spin[1] * 0.4 * h; } }
      // fire at the ship, leading it a little
      const k = KINDS[e.kind];
      if (k.fire && e.z < -12 && e.z > -95 && !e.shielded) { e.fireT -= h; if (e.fireT <= 0) { e.fireT = k.fire * (0.8 + r() * 0.5); this._fire(e); } }
      // collisions with the ship
      if (e.z > -1.5 && e.z < 1.5 && Math.hypot(e.x - p.x, e.y - p.y) < e.r + R.ship) {
        if (e.kind === 'ring') { e.alive = false; p.shield = Math.min(p.maxShield, p.shield + 8); this.stats.rings++; this._points(e.pts, e); this.events.push(['ring', e.id]); }
        else if (e.kind === 'pickup') { e.alive = false; if (e.power === 'twin') p.twin = true; else if (e.power === 'shield') p.shield = Math.min(p.maxShield, p.shield + 25); else p.missileCd = 0; this.events.push(['pickup', e.power, e.id]); this._points(e.pts, e); }
        else if (!e.hit && !e.pat?.startsWith('boss')) { e.hit = true; this._hurt(e.kind === 'rock' ? Math.round(10 + 8 * e.size) : 25); this._kill(e, false); }
      }
      if (e.z > 12 || (e.pat && e.z > 8)) e.alive = false;
    }
    // lasers
    for (const s of this.shots) {
      const pz = s.z; s.z -= R.laser * h; s.x += s.vx * h; s.y += s.vy * h; s.life -= h;
      for (const e of this.ents) { if (!e.alive || e.kind === 'ring' || e.kind === 'pickup' || e.hp <= 0) continue; if (e.z < s.z - e.r || e.z > pz + e.r) continue; if (Math.hypot(e.x - s.x, e.y - s.y) < e.r + 0.25) { s.life = 0; this.stats.hits++; this._damage(e, 1, false); break; } }
    }
    this.shots = this.shots.filter((s) => s.life > 0);
    // missiles home in
    for (const m of this.missiles) {
      m.life -= h; const t = m.target; if (t && t.alive) { const dx = t.x - m.x, dy = t.y - m.y, dz = t.z - m.z, d = Math.hypot(dx, dy, dz) || 1, s = 70; m.vx += (dx / d * s - m.vx) * Math.min(1, h * 5); m.vy += (dy / d * s - m.vy) * Math.min(1, h * 5); m.vz += (dz / d * s - m.vz) * Math.min(1, h * 5); if (d < t.r + 0.5) { m.life = 0; this._damage(t, t.kind === 'bossTurret' || t.kind === 'bossCore' ? 6 : 99, true, m.n); } } else { m.vz -= 40 * h; }
      m.x += m.vx * h; m.y += m.vy * h; m.z += m.vz * h;
    }
    this.missiles = this.missiles.filter((m) => m.life > 0);
    // enemy shots
    for (const b of this.bullets) {
      b.x += b.vx * h; b.y += b.vy * h; b.z += b.vz * h; b.life -= h;
      if (Math.abs(b.z) < 0.8 && Math.hypot(b.x - p.x, b.y - p.y) < R.ship + 0.25) {
        if (p.roll > 0) { b.vz = -b.vz; b.vx = -b.vx; b.deflected = true; this.stats.deflects++; this.events.push(['deflect']); b.z -= 1; }
        else if (!b.deflected) { b.life = 0; this._hurt(9); }
      }
      if (b.deflected) for (const e of this.ents) if (e.alive && e.hp > 0 && !e.shielded && Math.abs(e.z - b.z) < e.r && Math.hypot(e.x - b.x, e.y - b.y) < e.r) { b.life = 0; this._damage(e, 3, false); break; }
    }
    this.bullets = this.bullets.filter((b) => b.life > 0 && b.z < 10);
    this.ents = this.ents.filter((e) => e.alive);
    // boss phases: the core opens once the turrets are gone
    if (this.boss) { const B = this.boss; if (B.core.shielded && B.turrets.every((t) => !t.alive || t.hp <= 0)) { B.core.shielded = false; B.phase = 2; this.events.push(['coreOpen']); } if (B.phase === 2 && B.core.alive) { B.fire = (B.fire || 0) - h; if (B.fire <= 0) { B.fire = 1.6; for (let i = 0; i < 10; i++) { const a = i / 10 * Math.PI * 2 + B.t; this.bullets.push({ x: B.core.x, y: B.core.y, z: B.core.z + 2, vx: Math.cos(a) * 4, vy: Math.sin(a) * 3, vz: R.bullet * 0.8, life: 5 }); } this.events.push(['efire', B.core.id]); } } }
    if (p.shield <= 0 && !this.over) { this.over = true; this.won = false; this.events.push(['dead']); }
  }
  _fire(e) {
    const p = this.p, n = e.kind === 'bomber' ? 3 : 1;
    for (let i = 0; i < n; i++) {
      const lead = Math.hypot(p.x - e.x, p.y - e.y, e.z) / R.bullet, tx = p.x + p.vx * lead + (i - (n - 1) / 2) * 2.2, ty = p.y + p.vy * lead, dx = tx - e.x, dy = ty - e.y, dz = 0 - e.z, d = Math.hypot(dx, dy, dz), s = R.bullet;
      this.bullets.push({ x: e.x, y: e.y, z: e.z + e.r, vx: dx / d * s, vy: dy / d * s, vz: dz / d * s, life: 5 });
    }
    this.events.push(['efire', e.id]);
  }
  _hurt(n) { const p = this.p; if (p.hitT > 0) return; p.shield = Math.max(0, p.shield - n * this.dmgMul); p.hitT = 0.35; this.stats.damage += n * this.dmgMul; this.combo = 0; this.events.push(['hurt', n]); }
  _damage(e, n, byMissile, multi = 1) {
    if (e.shielded) { this.events.push(['ping', e.id]); return; }
    e.hp -= n; this.events.push(['hit', e.id, e.kind]);
    if (e.hp <= 0) this._kill(e, true, byMissile, multi);
  }
  _kill(e, scored, byMissile = false, multi = 1) {
    e.alive = false; e.hp = 0; this.events.push(['boom', e.kind, e.x, e.y, e.z, e.r]);
    if (e.kind === 'rock') this.stats.rocksHit++;
    if (!scored) return;
    this.stats.kills++; this.stats.killsBy[e.kind] = (this.stats.killsBy[e.kind] || 0) + 1; if (byMissile) this.stats.missileKills++;
    this.combo = Math.min(8, this.combo + 1); this.comboT = 1.6;
    this._points(e.pts * (byMissile ? multi : 1), e);
    if (e.kind === 'bossCore') { this.stats.bossDead = true; this.over = true; this.won = true; for (const t of this.ents) if (t.pat === 'bossPart') t.alive = false; const ratio = this.stats.hits / Math.max(1, this.stats.fired); const bonus = Math.round(ratio * 10000 + this.p.shield * 50); this.score += bonus; this.events.push(['clear', bonus, ratio]); }
  }
  _points(n, e) { const m = 1 + Math.floor(this.combo / 2) * 0.5; const pts = Math.round(n * m); this.score += pts; this.events.push(['score', pts, e.x, e.y, e.z, m]); }
  progress() { return Math.min(1, this.d / this.stage.bossAt); }
}

/** Bot pilot: chase targets ahead, dodge shots and rocks, fire when lined up, roll at incoming fire, use missiles on groups. */
export function botPilot(run, { skill = 0.8, r = Math.random, state = {} } = {}) {
  const p = run.p, inp = { mx: 0, my: 0, fire: false, lock: false, roll: 0 };
  let tx = 0, ty = 0, best = Infinity;
  for (const e of run.ents) {
    if (e.z > -6 || e.z < -100) continue;
    if (e.kind === 'ring' || e.kind === 'pickup') { const sc = Math.abs(e.z) * 0.6 - 30; if (sc < best && e.z > -60) { best = sc; tx = e.x; ty = e.y; } continue; }
    if (e.shielded) continue;
    const sc = Math.hypot(e.x - p.x, e.y - p.y) + Math.abs(e.z) * 0.15 - (e.kind === 'bossTurret' || e.kind === 'bossCore' ? 20 : 0); if (sc < best) { best = sc; tx = e.x; ty = e.y; }
  }
  // aim error and slow reactions for weaker pilots
  state.errT = (state.errT || 0) - 1 / 60; if (state.errT <= 0) { state.errT = 0.4 + r() * 0.4; state.ex = (r() - 0.5) * (1 - skill) * 7; state.ey = (r() - 0.5) * (1 - skill) * 4; }
  let ax = tx + (state.ex || 0) - p.x, ay = ty + (state.ey || 0) - p.y;
  // avoid rocks and shots in the way
  for (const e of run.ents) if ((e.kind === 'rock' || (e.pat && e.z > -14)) && e.z > -42 && e.z < 2) { const dx = p.x - e.x, dy = p.y - e.y, d = Math.hypot(dx, dy), need = e.r + 1.8; if (d < need) { ax += (dx / (d || 1)) * (need - d) * 4 * skill; ay += (dy / (d || 1)) * (need - d) * 4 * skill; } }
  for (const b of run.bullets) if (!b.deflected && b.z > -14 && b.z < 0) { const dx = p.x - b.x, dy = p.y - b.y, d = Math.hypot(dx, dy); if (d < 2) { ax += (dx / (d || 1)) * (2 - d) * 3 * skill * skill; ay += (dy / (d || 1)) * (2 - d) * 3 * skill * skill; if (b.z > -4 && d < 1.2 && r() < skill * skill * 0.6) inp.roll = dx >= 0 ? 1 : -1; } }
  inp.mx = clamp(ax * 0.6, -1, 1); inp.my = clamp(ay * 0.6, -1, 1);
  inp.fire = run.ents.some((e) => e.hp > 0 && e.z < -4 && e.kind !== 'ring' && e.kind !== 'pickup' && Math.hypot(e.x - p.x, e.y - p.y) < e.r + 1.2) || r() < 0.1;
  const group = run.ents.filter((e) => e.hp > 0 && !e.shielded && e.kind !== 'rock' && e.z < -10 && e.z > -100 && Math.hypot(e.x - p.x, e.y - p.y) < 6).length;
  state.lockT = state.lockT || 0; if (p.missileCd <= 0 && (group >= 2 || run.boss) && skill > 0.3) { state.lockT += 1 / 120; inp.lock = state.lockT < 0.9; if (!inp.lock) state.lockT = 0; } else state.lockT = 0;
  return inp;
}
