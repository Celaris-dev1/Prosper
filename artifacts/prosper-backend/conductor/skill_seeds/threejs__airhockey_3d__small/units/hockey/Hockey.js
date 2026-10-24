// NEON PUCK: air hockey as pure logic, in metres on the table's surface. x runs across (rails at ±0.6), z along the
// table (your goal at +1.2, the rival's at -1.2). The puck glides on air with a whisper of drag, bounces off rounded
// rails, and takes the striking mallet's speed; mallets are limited to their own half and to a top speed and
// acceleration. Goals are slots in the end rails. A bot defends the line between the puck and its goal, strikes
// straight or banks off the rails when the puck is on its side, and clears a puck stuck in its corner.

export const T = { W: 0.6, L: 1.2, goal: 0.17, puck: 0.042, mallet: 0.07, corner: 0.14, maxPuck: 11, malletSpeed: 7.5, malletAcc: 90 };
export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

/** The rail outline as segments (rounded corners, goal mouths left open). */
export function rails() {
  const { W, L, goal: G, corner: C } = T, segs = [], arc = (cx, cz, a0, a1) => { const n = 6; for (let i = 0; i < n; i++) { const p = a0 + (a1 - a0) * i / n, q = a0 + (a1 - a0) * (i + 1) / n; segs.push([[cx + Math.cos(p) * C, cz + Math.sin(p) * C], [cx + Math.cos(q) * C, cz + Math.sin(q) * C]]); } };
  segs.push([[-W, -L + C], [-W, L - C]], [[W, -L + C], [W, L - C]]);
  for (const s of [-1, 1]) { segs.push([[-W + C, s * L], [-G, s * L]], [[G, s * L], [W - C, s * L]]); }
  arc(-W + C, -L + C, Math.PI, Math.PI * 1.5); arc(W - C, -L + C, Math.PI * 1.5, Math.PI * 2); arc(W - C, L - C, 0, Math.PI / 2); arc(-W + C, L - C, Math.PI / 2, Math.PI);
  return segs;
}
function closest(px, pz, a, b) { const abx = b[0] - a[0], abz = b[1] - a[1], t = clamp(((px - a[0]) * abx + (pz - a[1]) * abz) / (abx * abx + abz * abz), 0, 1); return [a[0] + abx * t, a[1] + abz * t]; }

export class Table {
  constructor({ to = 7, seed = 1, speed = 1 } = {}) {
    this.segs = rails(); this.r = mulberry(seed); this.to = to; this.speedMul = speed;
    this.puck = { x: 0, z: 0, vx: 0, vz: 0 }; this.m = [{ x: 0, z: T.L - 0.2, vx: 0, vz: 0, tx: 0, tz: T.L - 0.2 }, { x: 0, z: -T.L + 0.2, vx: 0, vz: 0, tx: 0, tz: -T.L + 0.2 }];
    this.score = [0, 0]; this.over = false; this.winner = null; this.events = []; this.t = 0; this.pause = 0; this.lastHit = -1;
    this.stats = { hits: [0, 0], shots: [0, 0], saves: [0, 0], walls: 0, maxSpeed: 0, goals: [], longest: 0, rally: 0 };
    this.faceoff(this.r() < 0.5 ? 0 : 1);
  }
  /** Put the puck on side i (0 yours, 1 the rival's) for a restart. */
  faceoff(i) { const p = this.puck; p.x = (this.r() - 0.5) * 0.3; p.z = (i === 0 ? 1 : -1) * 0.42; p.vx = p.vz = 0; this.pause = 0.8; this.events.push(['faceoff', i]); this.stats.rally = 0; }
  /** Where mallet i wants to go (clamped to its half and the rails). */
  aim(i, x, z) { const m = this.m[i], s = i === 0 ? 1 : -1, R = T.mallet; m.tx = clamp(x, -T.W + R, T.W - R); m.tz = s > 0 ? clamp(z, R + 0.01, T.L - R) : clamp(z, -T.L + R, -R - 0.01); }
  step(dt) {
    if (this.over) return;
    const n = Math.max(1, Math.ceil(dt / (1 / 600))); for (let k = 0; k < n; k++) this._sub(dt / n);
    this.t += dt;
  }
  _sub(h) {
    if (this.over) return;
    const p = this.puck, R = T.mallet, P = T.puck;
    // mallets chase their targets under a top speed and acceleration
    for (const [i, m] of this.m.entries()) {
      const dx = m.tx - m.x, dz = m.tz - m.z, d = Math.hypot(dx, dz), vmax = T.malletSpeed * this.speedMul * (m.spd || 1), want = Math.min(vmax, d / Math.max(h, 0.016) * 0.9);
      const wx = d > 1e-5 ? dx / d * want : 0, wz = d > 1e-5 ? dz / d * want : 0, ax = wx - m.vx, az = wz - m.vz, a = Math.hypot(ax, az), lim = T.malletAcc * h;
      if (a > lim) { m.vx += ax / a * lim; m.vz += az / a * lim; } else { m.vx = wx; m.vz = wz; }
      m.x += m.vx * h; m.z += m.vz * h; const s = i === 0 ? 1 : -1;
      m.x = clamp(m.x, -T.W + R, T.W - R); m.z = s > 0 ? clamp(m.z, R + 0.005, T.L - R) : clamp(m.z, -T.L + R, -R - 0.005);
    }
    if (this.pause > 0) { this.pause -= h; return; }
    // puck glides
    p.vx *= 1 - 0.12 * h; p.vz *= 1 - 0.12 * h; p.x += p.vx * h; p.z += p.vz * h;
    // goal: through the slot in an end rail
    if (Math.abs(p.z) > T.L + P && Math.abs(p.x) < T.goal) { const scorer = p.z > 0 ? 1 : 0; this._goal(scorer); return; }
    if (Math.abs(p.z) > T.L + 0.3 || Math.abs(p.x) > T.W + 0.2) { this.faceoff(p.z > 0 ? 0 : 1); return; }   // safety net
    // rails
    for (const [a, b] of this.segs) { const [cx, cz] = closest(p.x, p.z, a, b), dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz); if (d < P && d > 1e-7) { const nx = dx / d, nz = dz / d, vn = p.vx * nx + p.vz * nz; p.x = cx + nx * P; p.z = cz + nz * P; if (vn < 0) { p.vx -= 1.88 * vn * nx; p.vz -= 1.88 * vn * nz; this.stats.walls++; if (vn < -0.6) this.events.push(['rail', -vn, p.x, p.z]); } } }
    // goal mouth posts
    for (const sx of [-1, 1]) for (const sz of [-1, 1]) { const cx = sx * T.goal, cz = sz * T.L, dx = p.x - cx, dz = p.z - cz, d = Math.hypot(dx, dz); if (d < P && d > 1e-7) { const nx = dx / d, nz = dz / d, vn = p.vx * nx + p.vz * nz; p.x = cx + nx * P; p.z = cz + nz * P; if (vn < 0) { p.vx -= 1.8 * vn * nx; p.vz -= 1.8 * vn * nz; this.events.push(['post', -vn]); } } }
    // mallets strike: relative velocity reflects off the mallet, carrying the mallet's own speed
    for (const [i, m] of this.m.entries()) {
      const dx = p.x - m.x, dz = p.z - m.z, d = Math.hypot(dx, dz);
      if (d < R + P && d > 1e-7) {
        const nx = dx / d, nz = dz / d, rvx = p.vx - m.vx, rvz = p.vz - m.vz, vn = rvx * nx + rvz * nz;
        p.x = m.x + nx * (R + P); p.z = m.z + nz * (R + P);
        if (vn < 0) {
          p.vx -= 1.9 * vn * nx; p.vz -= 1.9 * vn * nz; const sp = Math.hypot(p.vx, p.vz); if (sp > T.maxPuck) { p.vx *= T.maxPuck / sp; p.vz *= T.maxPuck / sp; }
          const s = Math.hypot(p.vx, p.vz); this.stats.maxSpeed = Math.max(this.stats.maxSpeed, s); this.stats.hits[i]++; this.stats.rally++; this.stats.longest = Math.max(this.stats.longest, this.stats.rally);
          const toward = i === 0 ? p.vz < -1.5 : p.vz > 1.5; if (toward) this.stats.shots[i]++;
          if (this.lastHit === 1 - i && (i === 0 ? p.z > 0.5 : p.z < -0.5)) this.stats.saves[i]++;
          this.lastHit = i; this.events.push(['hit', i, s, p.x, p.z]);
        }
      }
    }
    // a puck squeezed between a mallet and a rail stays on the table
    p.x = clamp(p.x, -T.W + P, T.W - P); if (Math.abs(p.x) > T.goal - P * 0.5) p.z = clamp(p.z, -T.L + P, T.L - P);
  }
  _goal(scorer) {
    this.score[scorer]++; this.stats.goals.push([scorer, +Math.hypot(this.puck.vx, this.puck.vz).toFixed(2)]); this.events.push(['goal', scorer, this.score.slice()]); this.lastHit = -1;
    if (this.score[scorer] >= this.to) { this.over = true; this.winner = scorer; this.events.push(['over', scorer]); this.puck.vx = this.puck.vz = 0; this.puck.z = scorer === 0 ? -T.L - 0.1 : T.L + 0.1; return; }
    this.faceoff(1 - scorer);
  }
}

/** Where a puck moving in a straight line (with rail bounces folded in) will cross line z. */
export function crossX(p, z) {
  if (Math.abs(p.vz) < 0.05) return null; const t = (z - p.z) / p.vz; if (t < 0) return null;
  const W = T.W - T.puck; let x = p.x + p.vx * t; const span = 4 * W; x = ((x + W) % span + span) % span; if (x > 2 * W) x = span - x; return { x: x - W, t };
}

/** Bot for mallet i: defend the goal line, attack a puck on its side, clear a slow one. */
export function bot(tb, i, { skill = 0.7, r = Math.random, state = {}, dt = 1 / 60 } = {}) {
  const p = tb.puck, m = tb.m[i], s = i === 0 ? 1 : -1, home = s * (T.L - 0.16); m.spd = 0.5 + 0.5 * skill;
  state.react = (state.react || 0) + dt; state.cool = Math.max(0, (state.cool || 0) - dt);
  const onMySide = p.z * s > 0, coming = p.vz * s > 0.2;
  const delay = 0.04 + (1 - skill) * 0.16;
  if (state.react < delay) return; state.react = 0;
  state.err = state.err ?? 0; if (r() < 0.05) state.err = (r() - 0.5) * (1 - skill) * 0.25;
  if (tb.pause > 0) { tb.aim(i, 0, home); return; }
  if (coming && !(onMySide && Math.hypot(p.vx, p.vz) < 1.2)) {
    // defend: get between the puck and the goal where it will cross a line in front of the goal
    const line = s * (T.L - 0.22), c = crossX(p, line); const gx = c ? clamp(c.x, -T.goal * 1.6, T.goal * 1.6) : p.x * 0.4;
    const rush = c && c.t > 0.35 && skill > 0.5 && onMySide && Math.abs(p.z - line) < 0.7;   // step up and hit it back early
    if (rush) tb.aim(i, c.x + state.err, p.z + s * 0.12); else tb.aim(i, gx + state.err, line);
    return;
  }
  if (onMySide) {
    // attack: line up behind the puck on the line to a target (straight at goal or a bank off a rail), then drive through it
    if (!state.plan || state.cool <= 0 && r() < 0.02) { const bank = r() < 0.35 * skill; state.plan = { tx: bank ? (r() < 0.5 ? -1 : 1) * (2 * T.W - T.puck * 2) : (r() - 0.5) * T.goal * 1.2, cool: 0 }; state.cool = 1.5; }
    const gz = -s * T.L, tx = state.plan.tx + state.err, dx = tx - p.x, dz = gz - p.z, d = Math.hypot(dx, dz), ux = dx / d, uz = dz / d;
    const behindX = p.x - ux * (T.mallet + T.puck + 0.04), behindZ = p.z - uz * (T.mallet + T.puck + 0.04);
    const lined = Math.hypot(m.x - behindX, m.z - behindZ) < 0.05 + (1 - skill) * 0.04;
    if (lined || state.striking) { state.striking = (state.striking || 0) + dt; tb.aim(i, p.x + ux * 0.3, p.z + uz * 0.3); if (state.striking > 0.25) { state.striking = 0; state.plan = null; } }
    else tb.aim(i, behindX, behindZ);
    return;
  }
  // puck on the far side: guard the goal, shading toward the puck
  tb.aim(i, clamp(p.x * 0.5, -T.goal, T.goal) + state.err, home);
}
