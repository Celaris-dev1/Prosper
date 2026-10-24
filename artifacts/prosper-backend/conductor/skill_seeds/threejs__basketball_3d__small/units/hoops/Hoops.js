// HOOP SHOT: a three-point contest as pure logic. A ball with gravity, a little drag and backspin flies at a
// regulation hoop: an orange rim (a torus the ball bounces off), a glass backboard and the support behind it, then
// the floor. A basket counts when the ball drops down through the ring. The shot comes from a jump: the release
// timing against the top of the jump sets how true the arc is, the held power sets the distance, and left/right aim
// sets the line. Five racks around the arc, five balls each, the last of each rack a money ball worth two, against a
// clock; a bot shooter plays the contest and solves the same flight to aim.

export const COURT = { rimH: 3.05, rimR: 0.2286, tube: 0.01, ballR: 0.12, boardZ: -1.2, boardW: 1.83, boardH: 1.07, boardY: 2.9, hoopZ: -0.83, g: 9.81, drag: 0.012, restRim: 0.55, restBoard: 0.62, restFloor: 0.72 };
// rack spots on the three-point arc (6.75 m from the hoop), from the right corner round to the left corner
export const RACKS = [-82, -45, 0, 45, 82].map((deg) => { const a = deg * Math.PI / 180, r = 6.75; return { x: Math.sin(a) * r, z: COURT.hoopZ + Math.cos(a) * r, deg }; });

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = (r) => Math.sqrt(-2 * Math.log(1 - r() * 0.999999)) * Math.cos(6.2832 * r());

/** One shot in flight. From a release point with a velocity; step until it scores, misses or settles. */
export class Shot {
  constructor({ x, y, z, vx, vy, vz }, o = COURT) {
    this.o = o; this.p = { x, y, z }; this.v = { vx, vy, vz }; this.t = 0; this.done = false; this.made = false; this.events = []; this.rimHits = 0; this.board = false; this.wasAbove = y > o.rimH; this.swish = true;
  }
  step(dt) {
    const o = this.o, n = Math.max(1, Math.ceil(dt / 0.002)), h = dt / n;
    for (let i = 0; i < n && !this.done; i++) this._sub(h);
  }
  _sub(h) {
    const o = this.o, p = this.p, v = this.v, R = o.ballR, sp = Math.hypot(v.vx, v.vy, v.vz);
    v.vx -= o.drag * sp * v.vx * h; v.vy -= (o.g + o.drag * sp * v.vy) * h; v.vz -= o.drag * sp * v.vz * h;
    const py = p.y; p.x += v.vx * h; p.y += v.vy * h; p.z += v.vz * h; this.t += h;
    // rim: closest point on the ring circle, bounce off the tube
    const rr0 = Math.hypot(p.x, p.z - o.hoopZ), dx = rr0 < 1e-4 ? 1 : p.x, dz = rr0 < 1e-4 ? 0 : p.z - o.hoopZ, rr = rr0 < 1e-4 ? 1 : rr0, cx = dx / rr * o.rimR, cz = dz / rr * o.rimR;
    const ex = p.x - cx, ey = p.y - o.rimH, ez = p.z - (o.hoopZ + cz), ed = Math.hypot(ex, ey, ez), lim = R + o.tube;
    if (ed < lim && !o.ghost) {
      const nx = ex / ed, ny = ey / ed, nz = ez / ed, vn = v.vx * nx + v.vy * ny + v.vz * nz;
      if (vn < 0) { const k = (1 + o.restRim) * vn; v.vx -= k * nx; v.vy -= k * ny; v.vz -= k * nz; v.vx *= 0.92; v.vz *= 0.92; this.rimHits++; if (!this.made) this.swish = false; this.events.push(['rim', -vn]); }
      p.x = cx + nx * lim; p.y = o.rimH + ny * lim; p.z = o.hoopZ + cz + nz * lim;
    }
    // backboard: a vertical plane facing the shooter
    if (!o.ghost && p.z - R < o.boardZ && v.vz < 0 && Math.abs(p.x) < o.boardW / 2 && p.y > o.boardY - o.boardH * 0.3 && p.y < o.boardY + o.boardH * 0.7 && p.z > o.boardZ - 0.2) {
      p.z = o.boardZ + R; v.vz = -v.vz * o.restBoard; v.vx *= 0.9; if (!this.made) { this.board = true; this.swish = false; } this.events.push(['board', -v.vz]);
    }
    // through the ring, going down
    if (!this.made && py >= o.rimH && p.y < o.rimH && Math.hypot(p.x, p.z - o.hoopZ) < o.rimR - R * 0.35 && v.vy < 0) { this.made = true; this.events.push(['net', this.swish]); }
    if (this.made && p.y < o.rimH - 0.45) { v.vx *= 0.9; v.vz *= 0.9; }   // the net slows it
    // floor
    if (p.y < R) { p.y = R; if (v.vy < 0) { v.vy = -v.vy * o.restFloor; v.vx *= 0.85; v.vz *= 0.85; this.events.push(['floor', -v.vy]); } }
    if (this.t > 5 || (p.y <= R + 0.01 && Math.abs(v.vy) < 0.5) || (this.made && p.y < 1.2)) this.done = true;
    if (!this.made && p.y < o.rimH - 0.5 && v.vy < 0 && (Math.hypot(p.x, p.z - o.hoopZ) > 1.2 || p.y < 1.6)) this.done = true;
  }
  run() { while (!this.done) this.step(1 / 60); return this; }
}

/** The release velocity that drops the ball through the centre of the ring from (x, y, z) with a given launch angle. */
export function solve(from, angle = 0.92, o = COURT) {
  const dx = -from.x, dz = o.hoopZ - from.z, dist = Math.hypot(dx, dz), yaw = Math.atan2(dx, -dz);
  let lo = 4, hi = 14;
  for (let i = 0; i < 40; i++) {
    const s = (lo + hi) / 2, hv = s * Math.cos(angle), sh = new Shot({ ...from, vx: Math.sin(yaw) * hv, vy: s * Math.sin(angle), vz: -Math.cos(yaw) * hv }, { ...o, ghost: true });
    // fly the ball with no rim and find where it crosses the rim height on the way down
    let crossed = null; for (let k = 0; k < 3000 && !crossed; k++) { const py = sh.p.y; sh._sub(0.002); if (py >= o.rimH && sh.p.y < o.rimH && sh.v.vy < 0) crossed = Math.hypot(sh.p.x - from.x, sh.p.z - from.z); if (sh.p.y < 0.2) break; }
    if (!crossed || crossed < dist) lo = s; else hi = s;
  }
  return { speed: (lo + hi) / 2, yaw, angle };
}

/** The player's (or bot's) shot: power 0..1 against the ideal, release timing error (seconds from the top of the jump),
 *  aim offset (radians). Jump height lifts the release point; releasing early or late flattens or loops the arc. */
export function release(rack, { power = 1, timing = 0, aim = 0, height = 1.85 }, o = COURT) {
  const from = { x: rack.x, y: height + 0.35, z: rack.z }, s = solve(from, 0.92, o);
  const angle = s.angle - timing * 0.9, speed = s.speed * (0.82 + 0.18 * power) * (1 + Math.abs(timing) * 0.06) * (power > 1 ? 1 + (power - 1) * 0.5 : 1);
  const yaw = s.yaw + aim, hv = speed * Math.cos(angle);
  return new Shot({ ...from, vx: Math.sin(yaw) * hv, vy: speed * Math.sin(angle), vz: -Math.cos(yaw) * hv }, o);
}

/** The contest: racks of five, the fifth a money ball worth two, a clock; extra seconds per made money ball optional. */
export class Contest {
  constructor({ time = 60, racks = RACKS.length } = {}) { this.time = time; this.left = time; this.rack = 0; this.ball = 0; this.score = 0; this.made = 0; this.shots = 0; this.log = []; this.racks = racks; this.over = false; this.streak = 0; this.best = 0; }
  get money() { return this.ball === 4; }
  get spot() { return RACKS[this.rack % RACKS.length]; }
  tick(dt) { if (this.over) return; this.left = Math.max(0, this.left - dt); if (this.left <= 0) this.over = true; }
  shot(made, swish = false) {
    if (this.over) return 0; const pts = made ? (this.money ? 2 : 1) : 0;
    this.score += pts; this.shots++; if (made) { this.made++; this.streak++; this.best = Math.max(this.best, this.streak); } else this.streak = 0;
    this.log.push({ rack: this.rack, ball: this.ball, made, money: this.money, swish });
    this.ball++; if (this.ball >= 5) { this.ball = 0; this.rack++; if (this.rack >= this.racks) this.over = true; }
    return pts;
  }
}

/** Bot shooter: near-ideal power with gaussian error in timing and aim; skill 0..1. */
export function botRelease(rack, { skill = 1, r = Math.random } = {}) {
  return release(rack, { power: 1 + gauss(r) * 0.03 * (1.4 - skill), timing: gauss(r) * 0.045 * (1.3 - skill), aim: gauss(r) * 0.012 * (1.3 - skill) });
}
