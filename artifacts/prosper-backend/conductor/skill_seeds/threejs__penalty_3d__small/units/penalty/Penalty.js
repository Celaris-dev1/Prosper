// SPOT KICK: a penalty shootout as pure logic. The kicker picks a spot in the goal, a power and a curl; the harder the
// strike the faster the ball, but the wider the scatter around the aim (and over-hit balls rise). The ball flies with
// gravity, drag and curl into a regulation goal: posts and crossbar it can ring off, the net behind. The keeper stands
// on the line and dives: either a guess committed before the kick or a reaction after it, moving along a reach arc
// with a limited speed; the ball is saved if it arrives inside the keeper's reach at that moment. Five kicks each,
// alternating, then sudden death, ending early once one side cannot catch up. Bots kick and keep in tests.

export const PITCH = { goalW: 7.32, goalH: 2.44, goalZ: -11, post: 0.06, ballR: 0.11, g: 9.81, drag: 0.012, netDepth: 2.0 };
export const KEEPER = { reach: 3.1, height: 1.9, speed: 7.4, body: 0.45, hands: 0.38, react: 0.24, jump: 2.55 };

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = (r) => Math.sqrt(-2 * Math.log(1 - r() * 0.999999)) * Math.cos(6.2832 * r());

/** The kick: aim (x across the goal, y up, metres on the goal plane), power 0..1, curl -1..1 (+ bends to the right).
 *  Scatter grows with power and with how far the aim is from the middle; a little randomness via r. */
export function strike({ x, y, power = 0.7, curl = 0 }, r = Math.random, skill = 1) {
  const speed = 16 + power * 15, spread = (0.12 + Math.pow(Math.max(0, power - 0.55), 2) * 2.4) * (2.0 - skill * 1.2);
  const ax = x + gauss(r) * spread, ay = Math.max(0.05, y + gauss(r) * spread * 0.8 + Math.max(0, power - 0.85) * 1.6);
  return { ax, ay, speed, curl };
}

export class Kick {
  /** From the spot toward the aimed point; curl bends the path, so the launch is aimed off to compensate. */
  constructor({ ax, ay, speed, curl }, o = PITCH) {
    this.o = o; const dz = o.goalZ, T = Math.abs(dz) / (speed * 0.97);
    this.curlA = curl * 7; const bx = ax - 0.5 * this.curlA * T * T;
    this.p = { x: 0, y: o.ballR, z: 0 }; this.v = { x: bx / T, y: (ay - o.ballR + 0.5 * o.g * T * T) / T, z: dz / T };
    this.t = 0; this.done = false; this.result = null; this.events = []; this.arrive = null; this.T = T;
  }
  step(dt, keeper = null) {
    const n = Math.max(1, Math.ceil(dt / 0.002)), h = dt / n;
    for (let i = 0; i < n && !this.done; i++) this._sub(h, keeper);
  }
  _sub(h, kp) {
    const o = this.o, p = this.p, v = this.v, R = o.ballR, sp = Math.hypot(v.x, v.y, v.z);
    v.x += (this.curlA * (this.arrive ? 0 : 1) - o.drag * sp * v.x) * h; v.y -= (o.g + o.drag * sp * v.y) * h; v.z -= o.drag * sp * v.z * h;
    const pz = p.z; p.x += v.x * h; p.y += v.y * h; p.z += v.z * h; this.t += h;
    if (p.y < R) { p.y = R; v.y = Math.abs(v.y) * 0.55; v.x *= 0.9; v.z *= 0.9; }
    // keeper: the ball meets the keeper's reach as it crosses the line region
    if (kp && !this.arrive && p.z < -9.5) { const hit = kp.covers(p.x, p.y, p.z); if (hit) { this.arrive = { x: p.x, y: p.y }; this.result = 'saved'; this.events.push(['save', hit]); v.z = Math.abs(v.z) * 0.35; v.x = (p.x - kp.x) * 2 + (Math.random() - 0.5) * 3; v.y = Math.abs(v.y) * 0.4 + 2; } }
    // goal frame: posts and crossbar
    if (pz > o.goalZ - 0.3 && p.z < o.goalZ + 0.3) {
      for (const sx of [-1, 1]) { const dx = p.x - sx * o.goalW / 2, dz = p.z - o.goalZ, d = Math.hypot(dx, dz); if (d < R + o.post && p.y < o.goalH + o.post) { const nx = dx / d, nz = dz / d, vn = v.x * nx + v.z * nz; if (vn < 0) { v.x -= 1.7 * vn * nx; v.z -= 1.7 * vn * nz; this.events.push(['post', sx]); } p.x = sx * o.goalW / 2 + nx * (R + o.post); p.z = o.goalZ + nz * (R + o.post); } }
      { const dy = p.y - o.goalH, dz = p.z - o.goalZ, d = Math.hypot(dy, dz); if (d < R + o.post && Math.abs(p.x) < o.goalW / 2) { const ny = dy / d, nz = dz / d, vn = v.y * ny + v.z * nz; if (vn < 0) { v.y -= 1.7 * vn * ny; v.z -= 1.7 * vn * nz; this.events.push(['bar']); } p.y = o.goalH + ny * (R + o.post); p.z = o.goalZ + nz * (R + o.post); } }
    }
    // crossing the goal line
    if (!this.result && pz >= o.goalZ && p.z < o.goalZ) { if (Math.abs(p.x) < o.goalW / 2 - R && p.y < o.goalH - R) { this.result = 'goal'; this.events.push(['goal']); this.arrive = { x: p.x, y: p.y }; } else { this.result = 'miss'; this.events.push(['miss']); this.arrive = { x: p.x, y: p.y }; } }
    // the net: slows and drops the ball behind the line
    if (this.result === 'goal' && p.z < o.goalZ - o.netDepth * 0.8) { v.z = Math.abs(v.z) * 0.1; v.x *= 0.3; v.y *= 0.3; }
    if (this.result === 'goal' && this.t > this.T + 0.9) this.done = true;
    if ((this.result === 'miss' || this.result === 'saved') && this.t > this.T + 1.0) this.done = true;
    if (!this.result && (p.z > 0.5 || this.t > 3)) { this.result = this.arrive ? 'saved' : 'miss'; this.done = true; }
    if (this.result === 'saved' && p.z > o.goalZ + 0.4 && v.z > 0 && p.z > -5) this.done = true;
  }
  run(kp) { while (!this.done) { this.step(1 / 60, kp); if (kp) kp.step(1 / 60); } return this; }
}

/** The keeper: on the line, a centre point that moves toward a dive target once committed. */
export class Keeper {
  constructor(o = KEEPER, pitch = PITCH) { this.o = o; this.pitch = pitch; this.x = 0; this.y = 1.0; this.t = 0; this.target = null; this.startAt = Infinity; this.moving = false; this.dived = 0; }
  /** Commit a dive toward (tx, ty) starting `delay` seconds from now. */
  dive(tx, ty, delay = 0) { this.target = { x: Math.max(-this.o.reach, Math.min(this.o.reach, tx)), y: Math.max(0.3, Math.min(this.o.jump, ty)) }; this.startAt = this.t + delay; }
  step(dt) {
    this.t += dt; if (!this.target || this.t < this.startAt) return; this.moving = true;
    const dx = this.target.x - this.x, dy = this.target.y - this.y, d = Math.hypot(dx, dy), s = this.o.speed * dt;
    if (d > s) { this.x += dx / d * s; this.y += dy / d * s; } else { this.x = this.target.x; this.y = this.target.y; }
    this.dived = Math.min(1, Math.hypot(this.x, this.y - 1) / 2.4);
  }
  /** Does the keeper's body or hands cover a ball at (x, y) near the line? The body spans from the feet toward the dive. */
  covers(x, y, z) {
    if (z > this.pitch.goalZ + 1.2) return null;
    const fx = this.x * 0.35, fy = 0.1, hx = this.x + (this.x - fx) * 0.25, hy = this.y + 0.55;   // feet to outstretched hands
    const ux = hx - fx, uy = hy - fy, L2 = ux * ux + uy * uy, t = Math.max(0, Math.min(1, ((x - fx) * ux + (y - fy) * uy) / L2));
    const cx = fx + ux * t, cy = fy + uy * t, d = Math.hypot(x - cx, y - cy), rad = t > 0.8 ? this.o.hands + this.o.body * 0.6 : this.o.body;
    return d < rad + this.pitch.ballR ? (t > 0.8 ? 'hands' : 'body') : null;
  }
}

/** Bot keeper: sometimes guesses a side early, otherwise reads the shot after a reaction delay. */
export function botKeep(k, kick, { skill = 0.7, r = Math.random } = {}) {
  if (r() < 0.45 - skill * 0.15) { const side = r() < 0.4 ? 0 : r() < 0.5 ? -1 : 1; k.dive(side * (1.6 + r() * 1.4), 0.4 + r() * 1.6, 0.05); }
  else { const err = (1.15 - skill) * 0.9; k.dive(kick.ax + gauss(r) * err, kick.ay + gauss(r) * err * 0.6, k.o.react + (1 - skill) * 0.12 + r() * 0.05); }
}
/** Bot kicker: aims for a side of the goal, low or high, with power and a touch of curl toward the corner. */
export function botAim({ skill = 0.7, r = Math.random } = {}) {
  const side = r() < 0.2 * (1.1 - skill) ? 0 : r() < 0.5 ? -1 : 1, x = side * (1.1 + skill * 1.2 + r() * (0.6 + skill * 0.4)), y = r() < 0.6 ? 0.3 + r() * 0.5 : 1.4 + r() * 0.8;
  return { x, y, power: 0.6 + r() * 0.3 * skill, curl: side * r() * 0.3 };
}

/** Shootout: five each alternating (A kicks first), then sudden death in pairs; early finish when out of reach. */
export class Shootout {
  constructor(n = 5) { this.n = n; this.kicks = [[], []]; this.turn = 0; this.winner = null; }
  get goals() { return this.kicks.map((k) => k.filter(Boolean).length); }
  add(scored) {
    if (this.winner !== null) return; this.kicks[this.turn].push(!!scored); this.turn = 1 - this.turn;
    const [a, b] = this.goals, na = this.kicks[0].length, nb = this.kicks[1].length;
    if (na <= this.n || nb < this.n) { const leftA = Math.max(0, this.n - na), leftB = Math.max(0, this.n - nb); if (a > b + leftB) this.winner = 0; else if (b > a + leftA) this.winner = 1; else if (na === this.n && nb === this.n && a !== b) this.winner = a > b ? 0 : 1; }
    else if (na === nb && a !== b) this.winner = a > b ? 0 : 1;
  }
  get suddenDeath() { return this.kicks[0].length >= this.n && this.kicks[1].length >= this.n; }
}
