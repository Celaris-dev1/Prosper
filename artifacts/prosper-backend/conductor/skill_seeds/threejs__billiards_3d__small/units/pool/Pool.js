// CUE CLUB: eight-ball pool as pure logic, in metres on the table plane (x along the long axis, z across). Balls are
// circles that roll with friction, bounce off each other and the cushions and drop into six pockets; the cue ball
// can carry follow, draw and side spin. Eight-ball rules decide turns, groups, fouls (scratch, no hit, wrong ball
// first) and the end. A bot picks shots by ghost-ball geometry and checks the best ones by simulating them.

export const TABLE = {
  L: 2.54, W: 1.27, r: 0.028575, cornerR: 0.062, sideR: 0.058, mouthCorner: 0.105, mouthSide: 0.06,
  roll: 0.3, damp: 0.24, cushionE: 0.74, ballE: 0.95, maxSpeed: 9, spinK: 0.55, sideK: 0.35,
};
export const SOLIDS = [1, 2, 3, 4, 5, 6, 7], STRIPES = [9, 10, 11, 12, 13, 14, 15];
export const groupOf = (n) => (n === 8 ? 'eight' : n === 0 ? 'cue' : n < 8 ? 'solids' : 'stripes');

export function pockets(o = TABLE) {
  const hx = o.L / 2, hz = o.W / 2, d = 0.022;
  return [[-hx - d, -hz - d, o.cornerR], [0, -hz - 0.035, o.sideR], [hx + d, -hz - d, o.cornerR], [-hx - d, hz + d, o.cornerR], [0, hz + 0.035, o.sideR], [hx + d, hz + d, o.cornerR]].map(([x, z, r], i) => ({ i, x, z, r }));
}

/** The standard rack: apex on the foot spot, the 8 in the middle, a solid and a stripe in the back corners. */
export function rack(o = TABLE, rng = Math.random) {
  const balls = [{ n: 0, x: -o.L / 4, z: 0, vx: 0, vz: 0, in: false }], d = o.r * 2 * 1.002, apex = o.L / 4;
  const order = [1, 9, 2, 10, 8, 3, 11, 4, 12, 5, 13, 6, 14, 7, 15];
  // shuffle all but the 8 (fixed in the centre) and keep one of each group in the back corners
  const rest = order.filter((n) => n !== 8);
  for (let i = rest.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [rest[i], rest[j]] = [rest[j], rest[i]]; }
  const slots = []; for (let row = 0; row < 5; row++) for (let k = 0; k <= row; k++) slots.push([apex + row * d * Math.sqrt(3) / 2, (k - row / 2) * d]);
  const centre = 4, cornerA = 10, cornerB = 14; let s = rest.filter((n) => n < 8), t = rest.filter((n) => n > 8);
  const fill = new Array(15).fill(0); fill[centre] = 8; fill[cornerA] = s.pop(); fill[cornerB] = t.pop();
  const left = [...s, ...t]; for (let i = left.length - 1; i > 0; i--) { const j = Math.floor(rng() * (i + 1)); [left[i], left[j]] = [left[j], left[i]]; }
  for (let i = 0; i < 15; i++) if (!fill[i]) fill[i] = left.pop();
  slots.forEach(([x, z], i) => balls.push({ n: fill[i], x, z: z + (rng() - 0.5) * 0.0004, vx: 0, vz: 0, in: false }));
  return balls;
}

/** One shot: step the balls until they all stop, recording first contact, pockets and cushion hits. */
export class Shot {
  constructor(balls, { angle, speed, follow = 0, side = 0 }, o = TABLE) {
    this.o = o; this.balls = balls.map((b) => ({ ...b })); this.pk = pockets(o); this.t = 0; this.done = false; this.events = [];
    this.first = null; this.potted = []; this.rails = 0; this.cushionAfter = false;
    const c = this.cue; const sp = Math.min(o.maxSpeed, speed); c.vx = Math.cos(angle) * sp; c.vz = Math.sin(angle) * sp;
    this.follow = follow; this.side = side; this.dir = [Math.cos(angle), Math.sin(angle)]; this.spinUsed = false;
  }
  get cue() { return this.balls.find((b) => b.n === 0); }
  step(dt) { const H = 1 / 720; let left = dt; while (left > 1e-9 && !this.done) { const h = Math.min(H, left); this._sub(h); left -= h; } }
  _sub(h) {
    const o = this.o, hx = o.L / 2 - o.r, hz = o.W / 2 - o.r; this.t += h; let moving = false;
    for (const b of this.balls) {
      if (b.in) continue;
      const v = Math.hypot(b.vx, b.vz); if (v < 1e-4) { b.vx = b.vz = 0; continue; }
      moving = true; const nv = Math.max(0, v - (o.roll + o.damp * v) * h); b.vx *= nv / v; b.vz *= nv / v;
      b.x += b.vx * h; b.z += b.vz * h;
      // pockets first: a ball whose centre reaches the pocket's capture circle drops
      for (const p of this.pk) if (Math.hypot(b.x - p.x, b.z - p.z) < p.r) { b.in = true; b.vx = b.vz = 0; this.potted.push(b.n); this.events.push(['pot', b.n, p.i]); break; }
      if (b.in) continue;
      // cushions, except across the pocket mouths
      const nearCornerX = Math.abs(Math.abs(b.x) - o.L / 2) < o.mouthCorner, nearCornerZ = Math.abs(Math.abs(b.z) - o.W / 2) < o.mouthCorner, nearSide = Math.abs(b.x) < o.mouthSide;
      if (Math.abs(b.x) > hx && !nearCornerZ) { b.x = Math.sign(b.x) * hx; b.vx = -b.vx * o.cushionE; b.vz *= 0.96; this._rail(b); }
      if (Math.abs(b.z) > hz && !nearCornerX && !nearSide) { b.z = Math.sign(b.z) * hz; b.vz = -b.vz * o.cushionE; b.vx *= 0.96; this._rail(b); }
      // anything that slips past a mouth without being caught is pushed back on the table
      if (Math.abs(b.x) > o.L / 2 + 0.05 || Math.abs(b.z) > o.W / 2 + 0.05) { b.x = Math.max(-hx, Math.min(hx, b.x)); b.z = Math.max(-hz, Math.min(hz, b.z)); b.vx *= -0.5; b.vz *= -0.5; }
    }
    // ball-ball collisions
    const bs = this.balls;
    for (let i = 0; i < bs.length; i++) for (let j = i + 1; j < bs.length; j++) {
      const a = bs[i], b = bs[j]; if (a.in || b.in) continue;
      const dx = b.x - a.x, dz = b.z - a.z, d = Math.hypot(dx, dz), rr = o.r * 2; if (d >= rr || d === 0) continue;
      const nx = dx / d, nz = dz / d, rel = (a.vx - b.vx) * nx + (a.vz - b.vz) * nz, push = (rr - d) / 2;
      a.x -= nx * push; a.z -= nz * push; b.x += nx * push; b.z += nz * push;
      if (rel <= 0) continue;
      const j2 = rel * (1 + o.ballE) / 2; a.vx -= j2 * nx; a.vz -= j2 * nz; b.vx += j2 * nx; b.vz += j2 * nz;
      if (a.n === 0 || b.n === 0) {
        const other = a.n === 0 ? b : a, cue = a.n === 0 ? a : b;
        if (this.first === null) this.first = other.n;
        // spin takes over after the first contact: follow keeps rolling forward, draw pulls back, side bends it off
        if (!this.spinUsed) { this.spinUsed = true; const s = rel * o.spinK; cue.vx += this.dir[0] * this.follow * s - this.dir[1] * this.side * rel * o.sideK; cue.vz += this.dir[1] * this.follow * s + this.dir[0] * this.side * rel * o.sideK; }
      }
      this.events.push(['click', rel]);
    }
    if (!moving || this.t > 30) { this.done = true; this.events.push(['stop']); }
  }
  _rail(b) { this.rails++; if (this.first !== null) this.cushionAfter = true; this.events.push(['rail', Math.hypot(b.vx, b.vz)]); }
}

/** Eight-ball referee: whose turn, groups, fouls and the winner. Players are 0 and 1. */
export class Match {
  constructor(o = TABLE, rng = Math.random) { this.o = o; this.balls = rack(o, rng); this.turn = 0; this.groups = [null, null]; this.ballInHand = false; this.broken = false; this.winner = null; this.log = []; this.shots = 0; }
  left(p) { const g = this.groups[p]; return g ? this.balls.filter((b) => !b.in && groupOf(b.n) === g).length : null; }
  onEight(p) { return this.groups[p] !== null && this.left(p) === 0; }
  legalTargets(p) {
    if (this.onEight(p)) return [8];
    const g = this.groups[p]; return this.balls.filter((b) => !b.in && b.n !== 0 && b.n !== 8 && (!g || groupOf(b.n) === g)).map((b) => b.n);
  }
  /** Apply a finished shot and return a summary: { foul, reason, potted, keep, winner }. */
  apply(shot) {
    const p = this.turn, opp = 1 - p, wasOnEight = this.onEight(p), targets = this.legalTargets(p); this.shots++;
    this.balls = shot.balls.map((b) => ({ ...b, vx: 0, vz: 0 }));
    const potted = shot.potted, scratch = potted.includes(0); let foul = false, reason = '';
    if (shot.first === null) { foul = true; reason = 'no ball hit'; }
    else if (!targets.includes(shot.first) && !(this.groups[p] === null && shot.first !== 8)) { foul = true; reason = `hit the ${shot.first} first`; }
    else if (this.groups[p] === null && shot.first === 8 && this.broken) { foul = true; reason = 'hit the 8 first'; }
    if (scratch) { foul = true; reason = 'scratch'; }
    const breakShot = !this.broken; this.broken = true;
    if (potted.includes(8)) {
      this.winner = !breakShot && wasOnEight && !foul ? p : breakShot && !scratch ? p : opp;
      return this._done({ foul, reason: this.winner === p ? 'potted the 8' : foul ? `8 with a foul (${reason})` : 'potted the 8 too early', potted, keep: false });
    }
    const real = potted.filter((n) => n !== 0);
    // groups are decided by the first legal pot after the break
    if (!this.groups[p] && !foul && !breakShot && real.length) { const g = groupOf(real[0]); this.groups[p] = g; this.groups[opp] = g === 'solids' ? 'stripes' : 'solids'; }
    const own = real.filter((n) => this.groups[p] ? groupOf(n) === this.groups[p] : true);
    const keep = !foul && own.length > 0;
    if (scratch) { const c = this.balls.find((b) => b.n === 0); c.in = false; c.x = -this.o.L / 4; c.z = 0; }
    this.ballInHand = foul; if (!keep) this.turn = opp;
    return this._done({ foul, reason, potted, keep });
  }
  _done(r) { this.log.push(r); return { ...r, winner: this.winner }; }
  /** Ball in hand: put the cue ball at a spot, nudged off any ball it would overlap. */
  placeCue(x, z) {
    const o = this.o, c = this.balls.find((b) => b.n === 0), hx = o.L / 2 - o.r * 1.5, hz = o.W / 2 - o.r * 1.5;
    c.x = Math.max(-hx, Math.min(hx, x)); c.z = Math.max(-hz, Math.min(hz, z)); c.in = false;
    for (let k = 0; k < 40; k++) { const hit = this.balls.find((b) => b !== c && !b.in && Math.hypot(b.x - c.x, b.z - c.z) < o.r * 2.1); if (!hit) break; c.z += o.r * 2.2 * (c.z > 0 ? -1 : 1); }
  }
}

const clearPath = (balls, x0, z0, x1, z1, skip, r) => {
  const dx = x1 - x0, dz = z1 - z0, L = Math.hypot(dx, dz) || 1, ux = dx / L, uz = dz / L;
  return !balls.some((b) => { if (b.in || skip.includes(b.n)) return false; const px = b.x - x0, pz = b.z - z0, t = px * ux + pz * uz; if (t < 0 || t > L) return false; return Math.abs(px * uz - pz * ux) < r * 2; });
};

/** Pick a shot for the player to move: ghost-ball candidates ranked by geometry, the best few checked by simulation. */
export function botShot(m, { err = 0, r = Math.random, sims = 8 } = {}) {
  const o = m.o, p = m.turn, cue = m.balls.find((b) => b.n === 0), pk = pockets(o), targets = m.legalTargets(p);
  if (m.ballInHand) {
    // ball in hand: line up straight behind the easiest target-pocket pair
    let best = null;
    for (const n of targets) { const b = m.balls.find((x) => x.n === n); for (const q of pk) { const dx = q.x - b.x, dz = q.z - b.z, d = Math.hypot(dx, dz), s = d; if (!best || s < best.s) best = { s, x: b.x - dx / d * 0.3, z: b.z - dz / d * 0.3 }; } }
    if (best) m.placeCue(best.x, best.z);
  }
  const cands = [];
  for (const n of targets) {
    const b = m.balls.find((x) => x.n === n);
    for (const q of pk) {
      const dx = q.x - b.x, dz = q.z - b.z, d = Math.hypot(dx, dz), gx = b.x - dx / d * o.r * 2, gz = b.z - dz / d * o.r * 2;
      const ax = gx - cue.x, az = gz - cue.z, ad = Math.hypot(ax, az), cut = Math.acos(Math.max(-1, Math.min(1, (ax * dx + az * dz) / (ad * d))));
      if (cut > 1.35) continue;
      const clear = clearPath(m.balls, cue.x, cue.z, gx, gz, [0, n], o.r) && clearPath(m.balls, b.x, b.z, q.x, q.z, [n], o.r);
      cands.push({ n, q: q.i, angle: Math.atan2(az, ax), score: (clear ? 0 : 3) + cut * 1.6 + d * 0.6 + ad * 0.3, dist: ad + d, cut });
    }
  }
  cands.sort((a, c) => a.score - c.score);
  let best = null;
  for (const c of cands.slice(0, sims)) for (const k of [0.9, 1.3, 1.9]) {
    const speed = Math.min(o.maxSpeed, (1.1 + c.dist * 1.5) * k / Math.max(0.35, Math.cos(c.cut)) ** 0.5), th = { angle: c.angle, speed, follow: 0.2, side: 0 };
    const s = new Shot(m.balls, th, o); while (!s.done) s.step(1 / 30);
    const own = s.potted.filter((n) => n !== 0 && (targets.includes(n) || (!m.groups[p] && n !== 8)));
    const bad = s.potted.includes(0) || (s.potted.includes(8) && !targets.includes(8)) || s.first === null || !targets.includes(s.first) && !(m.groups[p] === null && s.first !== 8);
    const val = (bad ? -10 : 0) + own.length * 5 + (s.potted.includes(8) && targets.includes(8) && !bad ? 20 : 0) - c.score * 0.2;
    if (!best || val > best.val) best = { val, th };
  }
  if (!best) { const b = m.balls.find((x) => x.n === targets[0]) || m.balls.find((x) => !x.in && x.n !== 0); best = { th: { angle: Math.atan2(b.z - cue.z, b.x - cue.x), speed: 2.5, follow: 0, side: 0 } }; }
  if (!m.broken) best = { th: { angle: Math.atan2(-cue.z, o.L / 4 - cue.x) + (r() - 0.5) * 0.01, speed: o.maxSpeed * 0.95, follow: 0.1, side: 0 } };
  return { ...best.th, angle: best.th.angle + (r() - 0.5) * 2 * err };
}
