// STRIKE LANE: ten-pin bowling as pure logic, in metres on the lane plane (x across, z from the foul line toward the
// pins). The ball rolls straight while the lane is oiled, then hooks with its spin; pins are circles that fall when
// struck hard enough and keep sliding, so a fallen pin can take out its neighbours (pin action). Scoring follows the
// ten-frame rules with strikes, spares and the tenth-frame bonus balls. A bot finds the pocket by simulating the roll.

export const LANE = {
  width: 1.054, length: 18.29, deck: 19.3, gutter: 0.235, oil: 12.2,
  ballR: 0.109, pinR: 0.061, lyingR: 0.075, ballMass: 7, pinMass: 1.55, pinGap: 0.3048,
  fallSpeed: 0.9,     // a pin struck with at least this relative speed (m/s) goes down
  hook: 1.6,           // lateral m/s² per unit of spin once the ball leaves the oil
  friction: 1.6,       // a fallen pin's slide slows by this (m/s²)
  minSpeed: 5, maxSpeed: 10,
};

/** Standard numbering: 1 is the head pin, 7-10 the back row (left to right, seen from the bowler). */
export function rack(o = LANE) {
  const pins = [], row = o.pinGap * Math.sqrt(3) / 2;
  let n = 1;
  for (let r = 0; r < 4; r++) for (let k = 0; k <= r; k++) pins.push({ n: n++, x: (k - r / 2) * o.pinGap, z: o.length + r * row, vx: 0, vz: 0, down: false, gone: false, tilt: 0, dir: 0 });
  return pins;
}

/** Cumulative score per frame (null while a strike or spare waits for its bonus balls), from a flat list of rolls. */
export function scoreFrames(rolls) {
  const out = []; let i = 0, total = 0;
  for (let f = 0; f < 10; f++) {
    if (i >= rolls.length) break;
    if (rolls[i] === 10) { if (rolls[i + 2] !== undefined) { total += 10 + rolls[i + 1] + rolls[i + 2]; out.push(total); } else out.push(null); i += 1; continue; }
    if (rolls[i + 1] === undefined) { out.push(null); break; }
    const two = rolls[i] + rolls[i + 1];
    if (two === 10) { if (rolls[i + 2] !== undefined) { total += 10 + rolls[i + 2]; out.push(total); } else out.push(null); }
    else { total += two; out.push(total); }
    i += 2;
  }
  return out;
}

/** Which frame and ball comes next, and whether the game is over, from the rolls so far. */
export function nextBall(rolls) {
  let i = 0;
  for (let f = 0; f < 9; f++) {
    if (i >= rolls.length) return { frame: f, ball: 0, over: false };
    if (rolls[i] === 10) { i += 1; continue; }
    if (i + 1 >= rolls.length) return { frame: f, ball: 1, over: false };
    i += 2;
  }
  const t = rolls.slice(i);
  if (t.length < 2) return { frame: 9, ball: t.length, over: false };
  if (t.length === 2) return t[0] === 10 || t[0] + t[1] === 10 ? { frame: 9, ball: 2, over: false } : { frame: 9, ball: 2, over: true };
  return { frame: 9, ball: 3, over: true };
}

/** Rack fresh pins for this ball? True on the first ball of a frame and after a strike / spare in the tenth. */
export function freshRack(rolls) {
  const nb = nextBall(rolls); if (nb.ball === 0) return true; if (nb.frame < 9) return false;
  let i = 0; for (let f = 0; f < 9; f++) i += rolls[i] === 10 ? 1 : 2;
  const t = rolls.slice(i);
  if (nb.ball === 1) return t[0] === 10;
  if (nb.ball === 2) return (t[0] === 10 && t[1] === 10) || (t[0] !== 10 && t[0] + t[1] === 10);
  return false;
}

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** One delivery: a ball and the standing pins, stepped in small fixed steps until everything is still. */
export class Roll {
  constructor(pins, { x = 0, angle = 0, speed = 8, spin = 0 }, o = LANE, rng = Math.random) {
    this.o = o; this.rng = rng; this.t = 0; this.done = false; this.events = [];
    this.pins = pins.filter((p) => !p.down && !p.gone).map((p) => ({ ...p, vx: 0, vz: 0 }));
    this.start = this.pins.length;
    const sp = Math.max(o.minSpeed, Math.min(o.maxSpeed, speed));
    this.ball = { x, z: 0, vx: Math.sin(angle) * sp, vz: Math.cos(angle) * sp, spin, gutter: false, gone: false, roll: 0 };
  }
  get knocked() { return this.pins.filter((p) => p.down).length; }
  step(dt) {
    const H = 1 / 480; let left = dt;
    while (left > 1e-9 && !this.done) { const h = Math.min(H, left); this._sub(h); left -= h; }
  }
  _sub(h) {
    const o = this.o, b = this.ball, half = o.width / 2; this.t += h;
    if (!b.gone) {
      if (!b.gutter && b.z > o.oil) b.vx += b.spin * o.hook * h;
      b.x += b.vx * h; b.z += b.vz * h; b.roll += Math.hypot(b.vx, b.vz) * h / o.ballR;
      if (!b.gutter && Math.abs(b.x) > half - o.ballR * 0.3 && b.z < o.length - 0.2) { b.gutter = true; b.vx = 0; b.x = Math.sign(b.x) * (half + o.gutter / 2); this.events.push(['gutter']); }
      if (b.gutter) b.x += (Math.sign(b.x) * (half + o.gutter / 2) - b.x) * Math.min(1, h * 20);
      if (b.z > o.deck + 0.3) { b.gone = true; this.events.push(['pit']); }
      if (!b.gutter) for (const p of this.pins) if (!p.gone) this._hit(b, p, o.ballR, o.ballMass, true);
    }
    for (const p of this.pins) {
      if (p.gone || !p.down) continue;
      const v = Math.hypot(p.vx, p.vz); if (v > 0) { const nv = Math.max(0, v - o.friction * h); p.vx *= nv / v; p.vz *= nv / v; }
      p.x += p.vx * h; p.z += p.vz * h; p.tilt = Math.min(Math.PI / 2, p.tilt + h * 9);
      if (p.z > o.deck || p.z < o.length - 1.2 || Math.abs(p.x) > half + 0.12) { p.gone = true; }
      for (const q of this.pins) if (q !== p && !q.gone) this._hit(p, q, p.down ? o.lyingR : o.pinR, o.pinMass, false);
    }
    const moving = this.pins.some((p) => !p.gone && p.down && Math.hypot(p.vx, p.vz) > 0.03 || (p.down && p.tilt < Math.PI / 2 && !p.gone));
    if ((b.gone || this.t > 7) && !moving) { this.done = true; this.events.push(['done', this.knocked]); }
  }
  // circle-circle impulse between a mover (ball or fallen pin) and a pin; a hard hit knocks a standing pin down
  _hit(a, p, ra, ma, isBall) {
    const dx = p.x - a.x, dz = p.z - a.z, d = Math.hypot(dx, dz), rr = ra + (p.down ? this.o.lyingR : this.o.pinR);
    if (d >= rr || d === 0) return;
    const nx = dx / d, nz = dz / d, rel = (a.vx - p.vx) * nx + (a.vz - p.vz) * nz;
    if (rel <= 0) { const push = (rr - d) / 2; p.x += nx * push; p.z += nz * push; return; }
    const mb = this.o.pinMass, e = 0.72, j = (1 + e) * rel / (1 / ma + 1 / mb);
    a.vx -= j / ma * nx; a.vz -= j / ma * nz; p.vx += j / mb * nx; p.vz += j / mb * nz;
    // a little scatter so pin action is lively; the rng is seeded in tests
    const s = (this.rng() - 0.5) * 0.25 * rel; p.vx += -nz * s; p.vz += nx * s;
    const sep = rr - d; p.x += nx * sep; p.z += nz * sep;
    if (!p.down && rel > this.o.fallSpeed) { p.down = true; p.dir = Math.atan2(p.vx, p.vz); this.events.push(['pin', p.n, rel, isBall]); }
    else if (!p.down) { p.vx = 0; p.vz = 0; this.events.push(['wobble', p.n]); }
  }
}

/** Where a ball thrown this way crosses the head pin's row, by simulating it alone (deterministic). */
export function trace(x, angle, speed, spin, o = LANE) {
  const r = new Roll([], { x, angle, speed, spin }, o); let guard = 0;
  while (r.ball.z < o.length && !r.ball.gutter && guard++ < 20000) r._sub(1 / 240);
  return { x: r.ball.x, gutter: r.ball.gutter };
}

/** Aim for a target x at the head pin: bisection on the launch angle. */
export function aimFor(target, { x = 0, speed = 8, spin = 0 } = {}, o = LANE) {
  let lo = -0.06, hi = 0.06;
  for (let k = 0; k < 30; k++) { const m = (lo + hi) / 2, t = trace(x, m, speed, spin, o); if (t.gutter ? (t.x > 0) : t.x > target) hi = m; else lo = m; }
  return (lo + hi) / 2;
}

/** The bot's throw for the pins left standing: pocket on a full rack, otherwise the middle of what remains. err adds aim noise. */
export function botThrow(pins, { err = 0, r = Math.random, spin = 0.55 } = {}, o = LANE) {
  const up = pins.filter((p) => !p.down && !p.gone);
  let target, sp = spin;
  if (up.length === 10) target = 0.065;                          // the 1-3 pocket for a right-handed hook
  else if (!up.length) target = 0;
  else {
    // aim at the front-most standing pin, offset toward the cluster's middle
    const front = up.reduce((a, p) => (p.z < a.z ? p : a)), mx = up.reduce((s, p) => s + p.x, 0) / up.length;
    target = front.x + Math.max(-0.05, Math.min(0.05, (mx - front.x) * 0.5)); sp = up.length <= 2 ? 0 : spin * 0.5;
  }
  const speed = 8.2, x = sp > 0 ? 0.2 : 0, angle = aimFor(target + (r() - 0.5) * 2 * err, { x, speed, spin: sp }, o);
  return { x, angle, speed, spin: sp };
}
