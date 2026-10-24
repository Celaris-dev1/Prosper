// POWDER RUN: downhill ski racing as pure logic. A seeded mountain course (slope profile, a winding piste between
// safety fences, gates, kicker jumps, trees beside the piste); a skier who carves turns up to the edge's grip, skids
// and scrubs speed past it, tucks for less drag, snowploughs to brake, flies off kickers and crashes into trees or by
// landing sideways. Gates must be passed between the poles (a missed gate costs seconds). Three disciplines differ in
// gate spacing, width, speed and jumps. A bot racer plays the courses in tests and sets the medal times.

export const SKI = { g: 9.81, drag: 0.0042, tuck: 0.55, mu: 0.045, turn: 1.7, gripR: 13, skid: 1.25, brake: 5.5, missPen: 3, crashPen: 1.6, kick: 0.32 };
export const DISCIPLINES = {
  slalom: { name: 'Slalom', len: 620, gates: 24, gap: 22, width: 5, sway: 7, angle: 0.3, jumps: 0, piste: 26 },
  giant: { name: 'Giant Slalom', len: 900, gates: 22, gap: 36, width: 7, sway: 11, angle: 0.32, jumps: 1, piste: 34 },
  downhill: { name: 'Downhill', len: 1400, gates: 16, gap: 78, width: 12, sway: 14, angle: 0.36, jumps: 3, piste: 42 },
};

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

export class Course {
  constructor(kind = 'giant', seed = 1) {
    const D = this.D = DISCIPLINES[kind], r = mulberry(seed); this.kind = kind; this.len = D.len;
    // slope profile: steep and gentle sections blended along the run
    this.sections = []; let d = 0; while (d < D.len + 200) { const l = 120 + r() * 160; this.sections.push({ d, l, a: D.angle * (0.6 + r() * 0.75) }); d += l; }
    this.sections[0].a = D.angle * 0.55;
    // piste centre line winds gently
    this.waves = [[r() * 6, 0.004 + r() * 0.004, 18 + r() * 14], [r() * 6, 0.011 + r() * 0.006, 6 + r() * 5]];
    // gates: alternate sides of the centre line, red and blue
    this.gates = []; const g0 = 50;
    for (let i = 0; i < D.gates; i++) { const gd = g0 + i * ((D.len - 90) / D.gates) + (r() - 0.5) * D.gap * 0.15, side = i % 2 ? 1 : -1; this.gates.push({ d: gd, x: this.cx(gd) + side * D.sway * (0.6 + r() * 0.5), w: D.width, color: i % 2 ? 'blue' : 'red' }); }
    // kickers on straight stretches between gates
    this.kickers = []; for (let k = 0; k < D.jumps; k++) { const i = Math.floor((k + 0.6) * D.gates / (D.jumps + 0.4)); const a = this.gates[i], b = this.gates[i + 1] || { d: a.d + 60, x: a.x }; const kd = a.d + (b.d - a.d) * 0.3; this.kickers.push({ d: kd, x: a.x + (b.x - a.x) * 0.3, len: 9, h: 1.6, w: 16 }); }
    // trees and rocks beside the piste, a few islands inside on wide courses
    this.trees = []; for (let i = 0; i < 900; i++) { const td = r() * (D.len + 80) - 20, side = r() < 0.5 ? -1 : 1, off = D.piste / 2 + 2 + Math.pow(r(), 1.5) * 70; this.trees.push({ x: this.cx(td) + side * off, d: td, r: 0.7 + r() * 0.5, s: 0.7 + r() * 0.9 }); }
    this._e = []; for (let i = 0; i <= Math.ceil((D.len + 300) / 2); i++) this._e.push(0);
    for (let i = 1; i < this._e.length; i++) this._e[i] = this._e[i - 1] - Math.tan(this.angleAt(i * 2 - 1)) * 2;
  }
  angleAt(d) { const S = this.sections; let i = 0; while (i < S.length - 1 && d > S[i + 1].d) i++; const a = S[i], b = S[i + 1] || a, t = Math.max(0, Math.min(1, (d - a.d) / 30)); const p = S[i - 1] || a; return p.a + (a.a - p.a) * t; }
  cx(d) { let x = 0; for (const [p, f, a] of this.waves) x += Math.sin(d * f + p) * a * Math.min(1, d / 120); return x; }
  /** Snow height at lateral x and downhill distance d (kickers included). */
  height(x, d) {
    const i = Math.max(0, Math.min(this._e.length - 2, Math.floor(d / 2))), t = d / 2 - i, e = this._e[i] + (this._e[i + 1] - this._e[i]) * Math.max(0, Math.min(1, t)) + (d < 0 ? -d * 0.3 : 0);
    const off = x - this.cx(d), bank = Math.abs(off) > this.D.piste / 2 ? (Math.abs(off) - this.D.piste / 2) * 0.35 : 0;
    let k = 0; for (const q of this.kickers) { const u = (d - (q.d - q.len)) / q.len; if (u > 0 && u < 1 && Math.abs(x - q.x) < q.w / 2) k = Math.max(k, q.h * u * u); }
    return e + bank + Math.sin(x * 0.21 + d * 0.13) * 0.25 + Math.sin(d * 0.051 - x * 0.08) * 0.4 + k;
  }
}

export class Skier {
  constructor(course, o = {}) {
    this.c = course; this.o = { ...SKI, ...o }; this.x = course.cx(0); this.d = 0; this.v = 4; this.th = 0; this.y = course.height(this.x, 0); this.vy = 0;
    this.air = false; this.t = 0; this.pen = 0; this.gate = 0; this.missed = 0; this.passed = 0; this.crashes = 0; this.crashT = 0; this.done = false; this.events = []; this.skidding = 0; this.edge = 0;
    this.input = { steer: 0, tuck: false, brake: false };
  }
  get time() { return this.t + this.pen; }
  step(dt) {
    if (this.done) return; const o = this.o, c = this.c, I = this.input; this.t += dt;
    if (this.crashT > 0) { this.crashT -= dt; if (this.crashT <= 0) { this.th = 0; this.v = 3; this.x += (c.cx(this.d) - this.x) * 0.3; this.y = c.height(this.x, this.d); } return; }
    const a = c.angleAt(this.d), cosA = Math.cos(a);
    if (!this.air) {
      // turning: carve up to the edge's grip; beyond it the skis skid and scrub speed
      const want = I.steer * o.turn * (I.tuck ? 0.45 : 1) * (I.brake ? 1.3 : 1), grip = this.v / o.gripR + 0.55;
      const om = Math.max(-Math.max(grip, Math.abs(want) * 0.8), Math.min(Math.max(grip, Math.abs(want) * 0.8), want));
      this.skidding = Math.max(0, Math.abs(want) - grip); this.edge = om;
      this.th = Math.max(-1.45, Math.min(1.45, this.th + om * dt));
      let acc = o.g * Math.sin(a) * Math.cos(this.th) - o.drag * this.v * this.v * (I.tuck ? o.tuck : 1) - o.mu * o.g * cosA - this.skidding * this.v * o.skid * 0.5 - (I.brake ? o.brake : 0) - Math.abs(Math.sin(this.th)) * 0.6;
      this.v = Math.max(0, this.v + acc * dt);
      const px = this.x, pd = this.d; this.x += this.v * Math.sin(this.th) * dt; this.d += this.v * Math.cos(this.th) * dt;
      const gh = c.height(this.x, this.d); this.y = gh;
      // kicker lips launch the skier
      for (const q of c.kickers) if (pd < q.d && this.d >= q.d && Math.abs(this.x - q.x) < q.w / 2 && this.v > 6) { this.air = true; this.vy = this.v * (o.kick * Math.min(1, 22 / this.v) - Math.tan(a)); this.y = gh + 0.05; this.events.push(['jump', this.v]); }
      // fences at the piste edge
      const off = this.x - c.cx(this.d), lim = c.D.piste / 2 + 1.5;
      if (Math.abs(off) > lim) { this.x = c.cx(this.d) + Math.sign(off) * lim; this.th *= -0.3; this.v *= 0.55; this.events.push(['fence']); }
    } else {
      this.x += this.v * Math.sin(this.th) * dt; this.d += this.v * Math.cos(this.th) * dt; this.vy -= o.g * dt; this.y += this.vy * dt;
      this.th += I.steer * 0.4 * dt; this.v -= o.drag * this.v * this.v * 0.6 * dt;
      const gh = c.height(this.x, this.d);
      if (this.y <= gh) { this.air = false; this.y = gh; const impact = -(this.vy + this.v * Math.tan(c.angleAt(this.d))); if (Math.abs(this.th) > 0.75 || impact > 11) this.crash('landing'); else { this.events.push(['land', impact]); this.v *= 0.97; } }
    }
    // trees
    if (!this.air || this.y - c.height(this.x, this.d) < 2) for (const tr of c.trees) { if (Math.abs(tr.d - this.d) < 1.6 && Math.hypot(tr.x - this.x, tr.d - this.d) < tr.r + 0.35) { this.crash('tree'); break; } }
    // gates
    while (this.gate < c.gates.length && this.d >= c.gates[this.gate].d) {
      const g = c.gates[this.gate]; if (Math.abs(this.x - g.x) <= g.w / 2) { this.passed++; this.events.push(['gate', this.gate]); } else { this.missed++; this.pen += o.missPen; this.events.push(['miss', this.gate]); }
      this.gate++;
    }
    if (this.d >= c.len) { this.done = true; this.events.push(['finish', this.time]); }
  }
  crash(why) { this.crashes++; this.pen += this.o.crashPen; this.crashT = 1.2; this.v = 0; this.air = false; this.events.push(['crash', why]); }
}

/** Bot racer: aims through the middle of the next gate (looking past it toward the one after), tucks on straights and
 *  brakes when a turn is too sharp for its speed. skill 0..1 scales how tight its line and speed control are. */
export function botSki(s, { skill = 1 } = {}) {
  const c = s.c, I = s.input, g = c.gates[s.gate], n = c.gates[s.gate + 1];
  let tx, td;
  if (g) { const after = n ? n.x : c.cx(g.d + 40); const lean = Math.max(-g.w * 0.3, Math.min(g.w * 0.3, (after - g.x) * 0.12)); tx = g.x + lean * skill; td = g.d; }
  else { tx = c.cx(c.len); td = c.len + 20; }
  // steer around kickers' edges is unnecessary; avoid trees near the line
  const want = Math.atan2(tx - s.x, Math.max(4, td - s.d)), err = want - s.th;
  I.steer = Math.max(-1, Math.min(1, err * (2.5 + skill * 2)));
  const sharp = Math.abs(err), vmax = 14 + skill * 14 - sharp * 18;
  I.brake = s.v > vmax + 4 && sharp > 0.25; I.tuck = sharp < 0.08 && !I.brake && s.v < 40;
  const kq = c.kickers.find((q) => q.d > s.d && q.d - s.d < 45); if (kq && s.v > 24 + skill * 4) { I.tuck = false; I.brake = s.v > 30; }
  if (s.air) { I.steer = Math.max(-1, Math.min(1, err * 3)); I.tuck = true; }
}
