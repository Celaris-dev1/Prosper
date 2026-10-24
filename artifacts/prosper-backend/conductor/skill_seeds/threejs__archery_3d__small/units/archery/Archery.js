// LONGBOW RANGE: target archery as pure logic. Arrows fly with gravity, air drag and a gusting crosswind; a hold at
// full draw steadies the sight for a few seconds before the arms start to shake; the sight can carry distance marks
// so the pin already allows for drop. Faces score 10 rings plus the inner X. Two formats: an Olympic set match against
// a bot archer (2 set points for winning an end of three, 1 for a tie, first to 6, a one-arrow shoot-off at 5-5) and a
// tour of four distances. A bot archer plays both, and solves the same ballistics to aim.

export const BOW = { v0: 62, drag: 0.0016, g: 9.81, eye: 1.55, center: 1.3, windK: 0.16, dt: 1 / 240 };
export const DISTANCES = [
  { d: 18, face: 0.2, name: '18 m · indoor face' }, { d: 30, face: 0.4, name: '30 m' }, { d: 50, face: 0.61, name: '50 m' }, { d: 70, face: 0.61, name: '70 m · Olympic' },
];

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = (r) => Math.sqrt(-2 * Math.log(1 - r() * 0.999999)) * Math.cos(6.2832 * r());

/** Wind over time: a base speed and direction with slow swings and short gusts (m/s, + blows to the right). */
export class Wind {
  constructor(base = 2, r = Math.random) { this.base = base; this.r = r; this.t = 0; this.ph = r() * 9; this.gust = 0; this.gustT = 2 + r() * 4; this.dir = r() < 0.5 ? -1 : 1; }
  step(dt) { this.t += dt; this.gustT -= dt; if (this.gustT <= 0) { this.gust = (this.r() - 0.4) * this.base * 1.2; this.gustT = 1.5 + this.r() * 4; } }
  get speed() { return this.dir * this.base * (0.75 + 0.35 * Math.sin(this.t * 0.31 + this.ph) + 0.15 * Math.sin(this.t * 1.13)) + this.gust * this.dir; }
}

/** An arrow in flight. pitch/yaw in radians (yaw + to the right), draw 0..1. Fly until it reaches the target plane. */
export class Arrow {
  constructor({ pitch, yaw, draw = 1, wind = 0, dist, o = BOW }) {
    const v = o.v0 * (0.55 + 0.45 * Math.min(1, draw)); this.o = o; this.dist = dist; this.wind = wind;
    this.x = 0; this.y = o.eye; this.z = 0; this.vx = Math.sin(yaw) * Math.cos(pitch) * v; this.vy = Math.sin(pitch) * v; this.vz = -Math.cos(yaw) * Math.cos(pitch) * v;
    this.t = 0; this.done = false; this.hit = null; this.path = [];
  }
  step(dt) {
    const o = this.o; let left = dt;
    while (left > 1e-9 && !this.done) {
      const h = Math.min(o.dt, left); left -= h;
      const sp = Math.hypot(this.vx, this.vy, this.vz);
      this.vx += (-o.drag * sp * this.vx + o.windK * (this.wind - this.vx)) * h; this.vy += (-o.drag * sp * this.vy - o.g) * h; this.vz += (-o.drag * sp * this.vz) * h;
      const pz = this.z; this.x += this.vx * h; this.y += this.vy * h; this.z += this.vz * h; this.t += h;
      if (this.z <= -this.dist) { const f = (-this.dist - pz) / (this.z - pz); this.x -= this.vx * h * (1 - f); this.y -= this.vy * h * (1 - f); this.z = -this.dist; this.done = true; this.hit = { x: this.x, y: this.y }; }
      else if (this.y <= 0) { this.done = true; this.hit = null; this.ground = { x: this.x, z: this.z }; }
      else if (this.t > 6) { this.done = true; }
    }
    return this;
  }
  run() { while (!this.done) this.step(0.05); return this; }
}

/** Ring score for a hit at (x, y) on a face of radius R centred at the bow's centre height: 10..1, 0 for a miss; X inner ten. */
export function score(hit, R, o = BOW) {
  if (!hit) return { s: 0, x: false, r: Infinity };
  const r = Math.hypot(hit.x, hit.y - o.center), ring = Math.floor(r / (R / 10));
  return { s: ring >= 10 ? 0 : 10 - ring, x: r < R / 20, r };
}

/** The pitch that lands an arrow at the centre height at this distance with no wind (the sight mark). */
export function sightMark(dist, draw = 1, o = BOW) {
  let lo = -0.05, hi = 0.25;
  for (let i = 0; i < 40; i++) { const m = (lo + hi) / 2, a = new Arrow({ pitch: m, yaw: 0, draw, dist, o }).run(); if (!a.hit || a.hit.y < o.center) lo = m; else hi = m; }
  return (lo + hi) / 2;
}

/** The yaw that cancels this wind at this distance (aim-off). */
export function windAim(dist, wind, pitch, draw = 1, o = BOW) {
  let lo = -0.08, hi = 0.08;
  for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2, a = new Arrow({ pitch, yaw: m, draw, wind, dist, o }).run(); if ((a.hit ? a.hit.x : 0) < 0) lo = m; else hi = m; }
  return (lo + hi) / 2;
}

/** Sight sway at full draw: shaky while settling, steady for a few seconds, then growing tremor; holding the breath
 *  steadies it more but only for a while. Returns the angular offset (radians) for time t at draw. */
export function sway(t, { breath = 0, stamina = 1, seed = 0 } = {}) {
  const settle = Math.max(0, 1 - t / 1.1), tire = Math.max(0, t - 4.5) * 0.45, amp = (0.0016 + 0.006 * settle + 0.003 * tire * tire) * (1 - 0.6 * breath) / (0.6 + 0.4 * stamina);
  return { x: amp * (Math.sin(t * 1.7 + seed) + 0.5 * Math.sin(t * 4.3 + seed * 2)), y: amp * (Math.cos(t * 1.3 + seed) + 0.5 * Math.sin(t * 3.7 + seed * 3)) };
}

/** Olympic set match: ends of 3 arrows; 2 points to the end winner, 1 each on a tie, first to 6; 5-5 goes to one arrow
 *  each, closest to the centre wins. */
export class SetMatch {
  constructor(dist = 70, face = 0.61) { this.dist = dist; this.face = face; this.sets = [0, 0]; this.ends = []; this.cur = [[], []]; this.winner = null; this.shootoff = false; this.so = [null, null]; }
  get turnsLeft() { return this.shootoff ? 1 : 3; }
  add(p, sc) {
    if (this.winner !== null) return;
    if (this.shootoff) { this.so[p] = sc; if (this.so[0] && this.so[1]) { const a = this.so[0], b = this.so[1]; this.winner = a.s !== b.s ? (a.s > b.s ? 0 : 1) : (a.r <= b.r ? 0 : 1); } return; }
    this.cur[p].push(sc);
    if (this.cur[0].length === 3 && this.cur[1].length === 3) {
      const t = this.cur.map((c) => c.reduce((s, x) => s + x.s, 0)); this.ends.push(t);
      if (t[0] > t[1]) this.sets[0] += 2; else if (t[1] > t[0]) this.sets[1] += 2; else { this.sets[0]++; this.sets[1]++; }
      this.cur = [[], []];
      if (this.sets[0] >= 6 && this.sets[0] > this.sets[1]) this.winner = 0; else if (this.sets[1] >= 6 && this.sets[1] > this.sets[0]) this.winner = 1;
      else if (this.sets[0] >= 5 && this.sets[1] >= 5 || this.ends.length >= 5) { if (this.sets[0] === this.sets[1]) this.shootoff = true; else this.winner = this.sets[0] > this.sets[1] ? 0 : 1; }
    }
  }
  /** Whose arrow is next: archers alternate within an end. */
  next() { if (this.shootoff) return this.so[0] ? 1 : 0; return this.cur[0].length <= this.cur[1].length ? 0 : 1; }
}

/** Tour: two ends of three at each distance, scores summed (max 240). */
export class Tour {
  constructor() { this.stage = 0; this.arrows = []; this.total = 0; this.done = false; this.xs = 0; }
  get spot() { return DISTANCES[this.stage]; }
  get left() { return 6 - (this.arrows.length % 6 === 0 && this.arrows.length ? 6 : this.arrows.length % 6); }
  add(sc) { this.arrows.push({ ...sc, stage: this.stage }); this.total += sc.s; if (sc.x) this.xs++; if (this.arrows.length % 6 === 0) { this.stage++; if (this.stage >= DISTANCES.length) this.done = true; } }
}

/** Bot shot: reads the wind with some error, aims with sight mark and aim-off, and lets go with sway and release error. */
export function botShot(dist, wind, { skill = 1, r = Math.random, o = BOW } = {}) {
  const pitch = sightMark(dist, 1, o), read = wind * (1 + gauss(r) * 0.25 * (1.2 - skill)), yaw = windAim(dist, read, pitch, 1, o);
  const e = 0.0011 + (1 - skill) * 0.004;
  return { pitch: pitch + gauss(r) * e, yaw: yaw + gauss(r) * e, draw: 1 };
}
