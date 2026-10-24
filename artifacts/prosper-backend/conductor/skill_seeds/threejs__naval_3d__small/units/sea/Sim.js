// BROADSIDE: the naval battle as pure logic. Ships sail on the XZ plane with a heading, a sail setting and momentum;
// cannons fire broadsides off either beam as real ballistic shots; islands block and scrape hulls; forts shoot at
// anything hostile in range; enemies come in waves (merchants that run, navy that hunts, a ghost ship at the end).
// No three.js here: the game draws this state and the tests play whole battles headless.

export const SEA = { radius: 230, gravity: 22, ballSpeed: 34, ballLift: 0.32, reload: 2.4, guns: 4, traverse: 0.7, arc: 0.6, foeDmg: 0.4, playerHp: 1.6, playerDmg: 1.5, patch: 0.3 };   // guns swing +-traverse rad off the beam; AI fires inside +-arc
export const CLASSES = {
  sloop:   { hp: 48,  speed: [0, 7, 12, 16], turn: 0.9,  halfL: 4.4, halfW: 2.0, guns: 3, dmg: 9,  range: 34 },
  brig:    { hp: 100, speed: [0, 6, 10, 13.5], turn: 0.7, halfL: 5.4, halfW: 2.3, guns: 4, dmg: 10, range: 38 },
  frigate: { hp: 150, speed: [0, 5.5, 9, 12], turn: 0.55, halfL: 6.6, halfW: 2.4, guns: 5, dmg: 11, range: 42 },
  ghost:   { hp: 320, speed: [0, 6, 9.5, 12.5], turn: 0.6, halfL: 6.6, halfW: 2.4, guns: 6, dmg: 13, range: 44 },
};

export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const wrap = (a) => { while (a > Math.PI) a -= 2 * Math.PI; while (a < -Math.PI) a += 2 * Math.PI; return a; };

/** Islands (circles with palms and maybe a fort) scattered from a seed, clear of the middle where the player starts. */
export function makeIslands(seed, n = 7) {
  const r = rng(seed * 31 + 7), out = [];
  for (let tries = 0; out.length < n && tries < 400; tries++) {
    const a = r() * Math.PI * 2, d = 50 + r() * (SEA.radius - 80), x = Math.cos(a) * d, z = Math.sin(a) * d, rad = 9 + r() * 12;
    if (out.some((i) => Math.hypot(i.x - x, i.z - z) < i.r + rad + 34)) continue;
    out.push({ id: out.length, x, z, r: rad, fort: out.length % 3 === 1 ? { hp: 120, reload: 0, range: 46 } : null });
  }
  return out;
}

export class Ship {
  constructor(id, cls, team, x, z, heading = 0) {
    const c = CLASSES[cls];
    Object.assign(this, { id, cls, team, x, z, heading, speed: 0, sail: team === 'player' ? 0 : 2, rudder: 0, hp: c.hp, maxHp: c.hp, reload: [0, 0], sunk: false, sinkT: 0, gold: 0, c, role: 'navy', aiT: 0 });
  }
  forward() { return [Math.sin(this.heading), Math.cos(this.heading)]; }      // bow is +Z at heading 0
  side(s) { const [fx, fz] = this.forward(); return s < 0 ? [fz, -fx] : [-fz, fx]; }   // s = -1 port (left), +1 starboard (right)
  /** Is the point inside the hull (an oriented ellipse-ish box)? */
  contains(px, pz, pad = 0) {
    const dx = px - this.x, dz = pz - this.z, [fx, fz] = this.forward();
    const along = dx * fx + dz * fz, across = dx * fz - dz * fx;
    return (along / (this.c.halfL + pad)) ** 2 + (across / (this.c.halfW + pad)) ** 2 <= 1;
  }
}

export class Battle {
  constructor({ seed = 1, waves = 4, difficulty = 'normal', playerClass = 'brig' } = {}) {
    this.r = rng(seed); this.seed = seed; this.waves = waves; this.diff = { easy: 0.7, normal: 1, hard: 1.35 }[difficulty] || 1;
    this.islands = makeIslands(seed); this.ships = []; this.balls = []; this.loot = []; this.events = []; this.t = 0; this.wave = 0; this.nextId = 1;
    this.player = this.add(new Ship(0, playerClass, 'player', 0, 0, 0)); this.player.hp = this.player.maxHp = Math.round(this.player.maxHp * SEA.playerHp); this.waveT = 3; this.over = null; this.kills = 0;
  }
  add(s) { s.id = this.nextId++; this.ships.push(s); return s; }
  hostiles() { return this.ships.filter((s) => s.team === 'enemy' && !s.sunk); }

  spawnWave() {
    this.wave++; const n = this.wave, last = n >= this.waves, r = this.r;
    if (n > 1) { const p = this.player, fix = Math.round(p.maxHp * SEA.patch); p.hp = Math.min(p.maxHp, p.hp + fix); this.events.push(['patch', fix]); }   // the crew patch the hull between waves
    const plan = last ? ['ghost', 'brig'] : n === 1 ? ['sloop', 'sloop'] : n === 2 ? ['sloop', 'brig', 'merchant'] : ['brig', 'frigate', 'sloop', 'merchant'].slice(0, 2 + Math.min(2, n - 2));
    for (const p of plan) {
      const a = r() * Math.PI * 2, d = SEA.radius * 0.8, x = this.player.x * 0.3 + Math.cos(a) * d, z = this.player.z * 0.3 + Math.sin(a) * d;
      const cls = p === 'merchant' ? 'brig' : p, s = this.add(new Ship(0, cls, 'enemy', clampR(x), clampR(z), Math.atan2(-x, -z)));
      if (p === 'merchant') { s.role = 'merchant'; s.gold = 60; s.hp = s.maxHp = 70; } else s.gold = cls === 'ghost' ? 200 : 25;
      s.hp = s.maxHp = Math.round(s.maxHp * this.diff);
    }
    this.events.push(['wave', n, last]);
  }

  /** Fire one beam. `aim` (optional {x, z}) swings the guns toward a target inside their traverse; range sets the elevation. */
  fire(ship, side, aim = null) {
    const i = side < 0 ? 0 : 1; if (ship.reload[i] > 0 || ship.sunk) return false;
    ship.reload[i] = SEA.reload * (ship.team === 'player' ? 1 : 2 / this.diff);
    let [sx, sz] = ship.side(side); const [fx, fz] = ship.forward(), n = ship.c.guns;
    let lift = SEA.ballLift;
    if (aim) {
      // lead the target: where it will be when the ball arrives, less the speed the ball takes from our own hull
      let ax = aim.x - ship.x, az = aim.z - ship.z, d = Math.hypot(ax, az);
      if (aim.forward) for (let k = 0; k < 2; k++) {
        const tf = d / SEA.ballSpeed, [tx, tz] = aim.forward();
        ax = aim.x + tx * aim.speed * tf - fx * ship.speed * tf - ship.x; az = aim.z + tz * aim.speed * tf - fz * ship.speed * tf - ship.z; d = Math.hypot(ax, az);
      }
      const beam = Math.atan2(sx, sz), want = Math.atan2(ax, az);
      const off = Math.max(-SEA.traverse, Math.min(SEA.traverse, wrap(want - beam))); sx = Math.sin(beam + off); sz = Math.cos(beam + off);
      lift = Math.max(0.12, Math.min(0.45, (SEA.gravity * d / (SEA.ballSpeed * SEA.ballSpeed)) / 2 + 0.02));   // flat-ish for close, higher for far
    }
    for (let g = 0; g < n; g++) {
      const off = (g / Math.max(1, n - 1) - 0.5) * ship.c.halfL * 1.2, spread = (this.r() - 0.5) * 0.06;
      const vx = (sx + fx * spread) * SEA.ballSpeed + fx * ship.speed, vz = (sz + fz * spread) * SEA.ballSpeed + fz * ship.speed;
      this.balls.push({ x: ship.x + fx * off + sx * ship.c.halfW, y: 1.6, z: ship.z + fz * off + sz * ship.c.halfW, vx, vy: SEA.ballSpeed * lift * (0.95 + this.r() * 0.1), vz, from: ship, dmg: ship.c.dmg * (ship.team === 'player' ? SEA.playerDmg : SEA.foeDmg * this.diff), t: 0 });
    }
    this.events.push(['fire', ship.id, side]);
    return true;
  }

  /** Steering for AI ships (and the test bot): get abeam of the target at gun range, fire when it is on a beam. */
  steerAI(s, target, dt) {
    const dx = target.x - s.x, dz = target.z - s.z, d = Math.hypot(dx, dz), want = Math.atan2(dx, dz);
    let goal;
    if (s.role === 'merchant') { goal = want + Math.PI; s.sail = 2; }      // run away (laden: never at full sail)
    else {
      const range = s.c.range * 0.8;
      // circle the target at range: aim to put it on a beam
      const side = wrap(want - s.heading) > 0 ? 1 : -1;
      // a spiral: abeam at the gun range, angled in when long, angled out when close
      const inward = Math.max(-0.8, Math.min(1.35, (d - range) / range * (d > range ? 2.6 : 1.6)));
      goal = d > range * 1.4 ? want : want - side * (Math.PI / 2 - inward);
      s.sail = d > range * 1.2 ? 3 : 2;
      // in a turning fight the line between the ships swings faster than a hull can turn: trim sail so the target
      // drifts onto the beam (shorten sail when it sits on the quarter, crowd on sail when it is ahead of the beam)
      const off = Math.abs(wrap(want - s.heading));
      if (d < range * 1.5) { if (off > Math.PI / 2 + 0.3) s.sail = 1; else if (off < Math.PI / 2 - 0.3) s.sail = 3; }
      // an island between us and the target: sail for a point off its near edge instead of circling behind it
      for (const i of this.islands) {
        const ax = i.x - s.x, az = i.z - s.z, along = (ax * dx + az * dz) / (d || 1), across = (ax * dz - az * dx) / (d || 1);
        if (along > 0 && along < d && Math.abs(across) < i.r + s.c.halfW + 8) {
          const k = across > 0 ? -1 : 1, px = i.x + (dz / d) * k * (i.r + 16), pz = i.z - (dx / d) * k * (i.r + 16);
          goal = Math.atan2(px - s.x, pz - s.z); s.sail = 3; break;
        }
      }
    }
    // islands: steer off anything close ahead
    const [fx, fz] = s.forward();
    for (const i of this.islands) {
      const ax = i.x - s.x, az = i.z - s.z, along = ax * fx + az * fz, across = ax * fz - az * fx;
      if (along > 0 && along < i.r + 16 && Math.abs(across) < i.r + s.c.halfW + 4) goal = s.heading + (across > 0 ? -1 : 1) * 1.2;
    }
    if (Math.hypot(s.x, s.z) > SEA.radius - 30) goal = Math.atan2(-s.x, -s.z);
    s.rudder = Math.max(-1, Math.min(1, wrap(goal - s.heading) * 2));
    if (s.role !== 'merchant' && d < s.c.range * 1.25) {
      const rel = wrap(want - s.heading);
      if (Math.abs(Math.abs(rel) - Math.PI / 2) < SEA.arc) this.fire(s, rel > 0 ? -1 : 1, target);   // positive bearing is the port (left) beam
    }
  }

  step(dt) {
    if (this.over) return;
    this.t += dt;
    if (!this.hostiles().length) { this.waveT -= dt; if (this.waveT <= 0) { if (this.wave >= this.waves) { this.over = 'won'; this.events.push(['won']); return; } this.spawnWave(); this.waveT = 4; } }
    for (const s of this.ships) {
      if (s.sunk) { s.sinkT += dt; continue; }
      if (s.team === 'enemy') {
        s.aiT -= dt; this.steerAI(s, this.player, dt);
        // a merchant that makes the edge of the map with the player far behind gets away (and its gold with it)
        if (s.role === 'merchant' && Math.hypot(s.x, s.z) > SEA.radius - 25 && Math.hypot(s.x - this.player.x, s.z - this.player.z) > 90) { s.sunk = true; s.sinkT = 99; this.events.push(['escaped', s.id]); continue; }
      }
      s.reload[0] = Math.max(0, s.reload[0] - dt); s.reload[1] = Math.max(0, s.reload[1] - dt);
      const top = s.c.speed[s.sail] * (s.hp < s.maxHp * 0.3 ? 0.75 : 1);
      s.speed += (top - s.speed) * Math.min(1, dt * 0.5);
      s.heading = wrap(s.heading + s.rudder * s.c.turn * dt * Math.min(1, 0.35 + s.speed / 8));
      const [fx, fz] = s.forward(); s.x += fx * s.speed * dt; s.z += fz * s.speed * dt;
      // islands scrape and stop
      for (const i of this.islands) {
        const dx = s.x - i.x, dz = s.z - i.z, d = Math.hypot(dx, dz), min = i.r + s.c.halfW + 1;
        if (d < min) { s.x = i.x + dx / d * min; s.z = i.z + dz / d * min; if (s.speed > 3) { this.damage(s, s.speed * 0.6, null); this.events.push(['scrape', s.id]); } s.speed *= 0.4; }
      }
      // edge of the map: turn them round
      const R = Math.hypot(s.x, s.z); if (R > SEA.radius) { s.x *= SEA.radius / R; s.z *= SEA.radius / R; s.speed *= 0.5; }
    }
    // ramming: ships push apart and both take damage
    for (let i = 0; i < this.ships.length; i++) for (let j = i + 1; j < this.ships.length; j++) {
      const a = this.ships[i], b = this.ships[j]; if (a.sunk || b.sunk) continue;
      const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz), min = (a.c.halfW + b.c.halfW) * 1.4;
      if (d < min && d > 1e-6) {
        const push = (min - d) / 2; a.x -= dx / d * push; a.z -= dz / d * push; b.x += dx / d * push; b.z += dz / d * push;
        const hit = Math.abs(a.speed - b.speed) * 0.4 + 1; if (a.team !== b.team) { this.damage(a, hit, b); this.damage(b, hit, a); }
      }
    }
    // forts fire lobbed shots at the player
    for (const i of this.islands) {
      const f = i.fort; if (!f || f.hp <= 0) continue; f.reload -= dt;
      const p = this.player, d = Math.hypot(p.x - i.x, p.z - i.z);
      if (d < f.range + i.r && f.reload <= 0) {
        f.reload = 4 / this.diff; const tFlight = d / SEA.ballSpeed, lead = [p.x + p.forward()[0] * p.speed * tFlight, p.z + p.forward()[1] * p.speed * tFlight];
        const dx = lead[0] - i.x, dz = lead[1] - i.z, dd = Math.hypot(dx, dz), vy = SEA.gravity * (dd / SEA.ballSpeed) / 2;
        this.balls.push({ x: i.x + dx / dd * i.r, y: 6, z: i.z + dz / dd * i.r, vx: dx / dd * SEA.ballSpeed, vy, vz: dz / dd * SEA.ballSpeed, from: { team: 'enemy', fort: i }, dmg: 6 * this.diff, t: 0 });
        this.events.push(['fortfire', i.id]);
      }
    }
    // cannonballs
    for (const b of this.balls) {
      b.t += dt; b.vy -= SEA.gravity * dt; b.x += b.vx * dt; b.y += b.vy * dt; b.z += b.vz * dt;
      if (b.y < 4) for (const s of this.ships) if (!s.sunk && s !== b.from && s.team !== b.from.team && s.contains(b.x, b.z, 0.4)) { this.damage(s, b.dmg, b.from); b.dead = true; this.events.push(['hit', s.id, b.x, b.z]); break; }
      if (!b.dead && b.from.team === 'player' && b.y < 8) for (const i of this.islands) if (i.fort && i.fort.hp > 0 && Math.hypot(b.x - i.x, b.z - i.z) < i.r * 0.6) { i.fort.hp -= b.dmg; b.dead = true; this.events.push(['forthit', i.id, b.x, b.z]); if (i.fort.hp <= 0) { this.events.push(['fortdown', i.id]); this.loot.push({ x: i.x + i.r + 4, z: i.z, gold: 80, heal: 0 }); } break; }
      if (!b.dead && b.y <= 0) { b.dead = true; this.events.push(['splash', b.x, b.z]); }
    }
    this.balls = this.balls.filter((b) => !b.dead && b.t < 6);
    // loot: sail over chests and barrels
    const p = this.player;
    for (const l of this.loot) if (!l.got && Math.hypot(l.x - p.x, l.z - p.z) < p.c.halfL) { l.got = true; p.gold += l.gold; p.hp = Math.min(p.maxHp, p.hp + l.heal); this.events.push(['loot', l.gold, l.heal]); }
    this.loot = this.loot.filter((l) => !l.got);
    this.ships = this.ships.filter((s) => !s.sunk || s.sinkT < 8);
    if (p.sunk && !this.over) { this.over = 'lost'; this.events.push(['lost']); }
  }

  damage(s, n, by) {
    if (s.sunk) return; s.hp -= n;
    if (s.hp <= 0) {
      s.hp = 0; s.sunk = true; this.events.push(['sunk', s.id, s.team]);
      if (s.team === 'enemy') { this.kills++; this.loot.push({ x: s.x, z: s.z, gold: s.gold, heal: 0 }, { x: s.x + 5, z: s.z - 4, gold: 0, heal: 25 }); }
    }
  }
}
const clampR = (v) => Math.max(-SEA.radius + 20, Math.min(SEA.radius - 20, v));

/** The player's autopilot for tests and the attract demo: the same broadside tactics, plus picking up loot. */
export function playerBot(battle, dt) {
  const p = battle.player, foes = battle.hostiles();
  const loot = battle.loot.slice().sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[0];
  const target = foes.sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[0];
  // loot first when it is close, or when the hull needs patching and there is a repair barrel about
  const heal = battle.loot.filter((l) => l.heal).sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[0];
  const go = heal && p.hp < p.maxHp * 0.5 ? heal : loot && Math.hypot(loot.x - p.x, loot.z - p.z) < 30 ? loot : null;
  if (go) { const want = Math.atan2(go.x - p.x, go.z - p.z); p.rudder = Math.max(-1, Math.min(1, wrap(want - p.heading) * 2)); p.sail = 3;
    if (target) { const rel = wrap(Math.atan2(target.x - p.x, target.z - p.z) - p.heading), d = Math.hypot(target.x - p.x, target.z - p.z);
      if (d < p.c.range * 1.25 && Math.abs(Math.abs(rel) - Math.PI / 2) < SEA.arc) battle.fire(p, rel > 0 ? -1 : 1, target); }
    return; }
  if (!target) { if (loot) { const want = Math.atan2(loot.x - p.x, loot.z - p.z); p.rudder = Math.max(-1, Math.min(1, wrap(want - p.heading) * 2)); p.sail = 2; } else p.sail = 1; return; }
  const save = p.role; p.role = 'navy'; battle.steerAI(p, target, dt); p.role = save;
}
