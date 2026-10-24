// STAR CARNIVAL: a pinball table as pure logic, in table units (the playfield is 10 wide and 20 long, y runs up the
// table away from the player; the slope's pull is a constant gravity down y). The ball rolls and bounces off walls
// and posts; slingshots and pop bumpers kick it; two flippers swing on their pivots and hand their own surface speed
// to the ball; a plunger lane launches it into the top arch. Rules: three rollover lanes that raise the bonus
// multiplier when all are lit (flippers rotate the lit lanes), a drop-target bank that scores and resets, two
// standups that light the jackpot, a skill shot for the lane lit at launch, ball save, three balls and an end-of-ball
// bonus. A bot flips when the ball comes down onto a flipper.

export const T = { W: 10, H: 20, r: 0.27, g: 22, tilt: 6.5 };
export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

const arc = (cx, cy, rad, a0, a1, n) => [...Array(n + 1)].map((_, i) => { const a = a0 + (a1 - a0) * i / n; return [cx + Math.cos(a) * rad, cy + Math.sin(a) * rad]; });
/** The layout: walls as polylines, posts, bumpers, slings, targets, lanes, flippers. Shared by physics and the 3D view. */
export function layout() {
  const L = {};
  // outer shell: left wall, the top arch (wide, so a launch curls round into the field), the plunger lane's outer wall
  L.walls = [
    [[0.3, -1], [0.3, 15.2], ...arc(5.0, 15.2, 4.7, Math.PI, 0, 20).slice(1), [9.7, 0.4]],
    [[9.0, -1], [9.0, 14.2]],                                   // plunger lane inner wall
    [[0.3, 4.6], [3.05, 2.45]], [[9.0, 4.6], [6.25, 2.45]],      // guides down to the flippers
    [[2.75, 16.6], [2.75, 15.5]], [[4.05, 16.9], [4.05, 15.7]], [[5.35, 16.9], [5.35, 15.7]], [[6.65, 16.6], [6.65, 15.5]],   // top lane guides
  ];
  L.posts = [[2.75, 15.5, 0.12], [4.05, 15.7, 0.12], [5.35, 15.7, 0.12], [6.65, 15.5, 0.12], [0.75, 7.7, 0.15], [0.75, 10.75, 0.15], [8.55, 8.5, 0.15], [8.55, 10.9, 0.15]];
  L.bumpers = [[3.45, 13.0], [6.25, 13.0], [4.85, 11.15]].map(([x, y]) => ({ x, y, r: 0.58, kick: 24 }));
  // slingshots: the kicking face of each triangle above the flippers
  L.slings = [{ a: [1.45, 6.2], b: [2.65, 4.0], tri: [[1.45, 6.2], [1.45, 4.75], [2.65, 4.0]], kick: 15 }, { a: [7.85, 6.2], b: [6.65, 4.0], tri: [[7.85, 6.2], [7.85, 4.75], [6.65, 4.0]], kick: 15 }];   // inlanes run underneath, down the guides
  L.drops = [0, 1, 2].map((i) => ({ a: [0.62, 8.05 + i * 0.85], b: [0.62, 8.7 + i * 0.85], up: true }));     // left bank, faces into the field
  L.standups = [{ a: [8.75, 8.9], b: [8.75, 9.6] }, { a: [8.75, 9.85], b: [8.75, 10.55] }];
  L.lanes = [[2.75, 4.05], [4.05, 5.35], [5.35, 6.65]];         // x ranges of the three rollover lanes, crossing y 16.2
  L.flippers = [{ px: 3.05, py: 2.1, len: 1.38, rest: -0.5, up: 0.45, side: 1 }, { px: 6.25, py: 2.1, len: 1.38, rest: -0.5, up: 0.45, side: -1 }];
  L.plunger = { x: 9.35, y0: 0.8 };
  return L;
}

const sub = (a, b) => [a[0] - b[0], a[1] - b[1]];
function closest(p, a, b) { const ab = sub(b, a), t = Math.max(0, Math.min(1, ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / (ab[0] * ab[0] + ab[1] * ab[1] || 1))); return [a[0] + ab[0] * t, a[1] + ab[1] * t, t]; }

export class Table {
  constructor({ balls = 3, save = 8, seed = 1, slope = 1 } = {}) {
    this.L = layout(); this.g = T.g * slope; this.r = mulberry(seed);
    this.segs = []; for (const w of this.L.walls) for (let i = 0; i < w.length - 1; i++) this.segs.push({ a: w[i], b: w[i + 1], e: 0.45 });
    for (const s of this.L.slings) { const [p, q, rr] = s.tri; this.segs.push({ a: p, b: q, e: 0.4 }, { a: q, b: rr, e: 0.4 }, { a: p, b: rr, e: 0.4 }); }
    this.flip = this.L.flippers.map((f) => ({ ...f, ang: f.rest, w: 0, on: false }));
    this.ballsTotal = balls; this.saveTime = save; this.ball = null; this.ballNo = 0; this.score = 0; this.over = false; this.events = [];
    this.lanesLit = [false, false, false]; this.mult = 1; this.drops = this.L.drops.map(() => true); this.dropReset = 0; this.standLit = [false, false]; this.jackpot = 0;
    this.skillLane = 1; this.plunge = 0; this.inLane = true; this.saveLeft = 0; this.bonus = 0; this.t = 0; this.stats = { bumpers: 0, slings: 0, flips: 0, drops: 0, lanes: 0, jackpots: 0, saves: 0, maxSpeed: 0 };
    this.newBall();
  }
  newBall() { this.saved = false; this.ballNo++; this.ball = { x: this.L.plunger.x, y: this.L.plunger.y0 + T.r, vx: 0, vy: 0 }; this.inLane = true; this.plunge = 0; this.skillLane = Math.floor(this.r() * 3); this.bonus = 0; this.events.push(['ball', this.ballNo]); }
  add(pts, why) { this.score += pts; this.bonus += Math.round(pts * 0.1); this.events.push(['score', pts, why]); }
  /** Flipper buttons: 0 left, 1 right. */
  setFlip(i, on) { const f = this.flip[i]; if (on && !f.on) { this.events.push(['flip', i]); this.stats.flips++; if (i === 0) this.lanesLit.push(this.lanesLit.shift()); else this.lanesLit.unshift(this.lanesLit.pop()); } f.on = on; }
  /** Pull (0..1) and let go of the plunger. */
  launch(power) { if (!this.inLane || !this.ball) return false; const b = this.ball; if (b.x < 9.05 || b.y > 3) return false; b.vy = 38 + power * 34; this.inLane = false; this.saveLeft = this.saved ? 0 : this.saveTime; this.skillArmed = 3.5; this.events.push(['launch', power]); return true; }
  step(dt) { const n = Math.max(1, Math.ceil(dt / 0.0012)); for (let i = 0; i < n; i++) this._sub(dt / n); this.t += dt; }
  _sub(h) {
    if (this.over || !this.ball) return;
    // flippers swing
    for (const f of this.flip) { const target = f.on ? f.up : f.rest, sp = f.on ? 26 : 16, d = target - f.ang; f.w = Math.abs(d) < 1e-4 ? 0 : Math.sign(d) * sp; const step = f.w * h; if (Math.abs(step) >= Math.abs(d)) { f.ang = target; f.w = 0; } else f.ang += step; }
    if (this.dropReset > 0) { this.dropReset -= h; if (this.dropReset <= 0 && this.ball && this.ball.x < 1.3 && this.ball.y > 7.5 && this.ball.y < 11) this.dropReset = 0.2; if (this.dropReset <= 0) { this.drops = this.drops.map(() => true); this.events.push(['dropsUp']); } }
    if (this.skillArmed > 0) this.skillArmed -= h; if (this.saveLeft > 0) this.saveLeft -= h; if (this.jackpot > 0) this.jackpot -= h;
    const b = this.ball, R = T.r; b.vy -= this.g * h; b.vx *= 1 - 0.05 * h; b.vy *= 1 - 0.05 * h;
    const py = b.y; b.x += b.vx * h; b.y += b.vy * h;
    if (!this.inLane && b.x > 9.0 && b.y < 13.5 && b.vy < 0) this.inLane = true;   // back down the shooter lane: it returns to the plunger
    if (this.inLane && b.x > 9.05) { if (b.y < this.L.plunger.y0 + R) { b.y = this.L.plunger.y0 + R; b.vy = 0; } b.x = Math.max(9.0 + R + 0.01, Math.min(9.7 - R, b.x)); }
    const bounce = (cx, cy, nx, ny, e, kick = 0, vs = [0, 0]) => { const rvx = b.vx - vs[0], rvy = b.vy - vs[1], vn = rvx * nx + rvy * ny; if (vn < 0) { b.vx -= (1 + e) * vn * nx; b.vy -= (1 + e) * vn * ny; b.vx *= 0.99; b.vy *= 0.99; } if (kick) { b.vx += nx * kick; b.vy += ny * kick; } return vn; };
    for (const s of this.segs) { const [cx, cy] = closest([b.x, b.y], s.a, s.b), dx = b.x - cx, dy = b.y - cy, d = Math.hypot(dx, dy); if (d < R && d > 1e-6) { const nx = dx / d, ny = dy / d; b.x = cx + nx * R; b.y = cy + ny * R; bounce(cx, cy, nx, ny, s.e); } }
    for (const [x, y, pr] of this.L.posts) { const dx = b.x - x, dy = b.y - y, d = Math.hypot(dx, dy); if (d < R + pr) { const nx = dx / d, ny = dy / d; b.x = x + nx * (R + pr); b.y = y + ny * (R + pr); bounce(x, y, nx, ny, 0.55); } }
    for (const [i, bp] of this.L.bumpers.entries()) { const dx = b.x - bp.x, dy = b.y - bp.y, d = Math.hypot(dx, dy); if (d < R + bp.r) { const nx = dx / d, ny = dy / d; b.x = bp.x + nx * (R + bp.r); b.y = bp.y + ny * (R + bp.r); const vn = bounce(bp.x, bp.y, nx, ny, 0.3); if (vn < 0.5) { b.vx += nx * bp.kick * 0.5; b.vy += ny * bp.kick * 0.5; const s = Math.hypot(b.vx, b.vy); if (s < bp.kick) { b.vx *= bp.kick / s; b.vy *= bp.kick / s; } this.stats.bumpers++; this.add(100 * this.mult, 'bumper'); this.events.push(['bumper', i]); } } }
    for (const [i, s] of this.L.slings.entries()) { const [cx, cy] = closest([b.x, b.y], s.a, s.b), dx = b.x - cx, dy = b.y - cy, d = Math.hypot(dx, dy); if (d < R + 0.02 && d > 1e-6) { const nx = dx / d, ny = dy / d, vn = b.vx * nx + b.vy * ny; if (vn < -1.5) { b.vx += nx * s.kick; b.vy += ny * s.kick; this.stats.slings++; this.add(30, 'sling'); this.events.push(['sling', i]); } } }
    for (const [i, t] of this.L.drops.entries()) { if (!this.drops[i] || b.x < t.a[0]) continue; const [cx, cy] = closest([b.x, b.y], t.a, t.b), dx = b.x - cx, dy = b.y - cy, d = Math.hypot(dx, dy); if (d < R + 0.06) { const nx = dx / d, ny = dy / d; b.x = cx + nx * (R + 0.06); b.y = cy + ny * (R + 0.06); bounce(cx, cy, nx, ny, 0.3); this.drops[i] = false; this.stats.drops++; this.add(500 * this.mult, 'drop'); this.events.push(['drop', i]); if (this.drops.every((x) => !x)) { this.add(5000 * this.mult, 'bank'); this.events.push(['bank']); this.dropReset = 1.2; } } }
    for (const [i, t] of this.L.standups.entries()) { const [cx, cy] = closest([b.x, b.y], t.a, t.b), dx = b.x - cx, dy = b.y - cy, d = Math.hypot(dx, dy); if (d < R + 0.06) { const nx = dx / d, ny = dy / d; b.x = cx + nx * (R + 0.06); b.y = cy + ny * (R + 0.06); const vn = bounce(cx, cy, nx, ny, 0.5); if (vn < -1) { this.standLit[i] = true; this.add(1000, 'standup'); this.events.push(['standup', i]); if (this.standLit.every(Boolean)) { this.jackpot = 15; this.standLit = [false, false]; this.events.push(['jackpotLit']); } } } }
    // rollover lanes: crossing y 16.2 downward inside a lane
    if (py >= 16.2 && b.y < 16.2) this.L.lanes.forEach(([x0, x1], i) => { if (b.x > x0 && b.x < x1) { this.stats.lanes++; this.add(250 * this.mult, 'lane'); this.events.push(['lane', i]); if (this.skillArmed > 0 && i === this.skillLane) { this.add(10000, 'skill'); this.events.push(['skill']); } this.skillArmed = 0; if (this.jackpot > 0) { this.add(25000, 'jackpot'); this.jackpot = 0; this.stats.jackpots++; this.events.push(['jackpot']); } this.lanesLit[i] = true; if (this.lanesLit.every(Boolean)) { this.mult = Math.min(5, this.mult + 1); this.lanesLit = [false, false, false]; this.events.push(['mult', this.mult]); } } });
    // flippers: a capsule from pivot to tip; the flipper's own speed at the contact point goes into the bounce
    for (const [i, f] of this.flip.entries()) {
      const ca = Math.cos(f.ang), sa = Math.sin(f.ang), tip = [f.px + f.side * ca * f.len, f.py + sa * f.len], [cx, cy, u] = closest([b.x, b.y], [f.px, f.py], tip);
      const fr = 0.24 - 0.12 * u, dx = b.x - cx, dy = b.y - cy, d = Math.hypot(dx, dy);
      if (d < R + fr && d > 1e-6) { const nx = dx / d, ny = dy / d, rx = cx - f.px, ry = cy - f.py, w = f.w * f.side, vs = [-w * ry, w * rx]; b.x = cx + nx * (R + fr); b.y = cy + ny * (R + fr); const vn = bounce(cx, cy, nx, ny, 0.3, 0, vs); if (vn < -6) this.events.push(['flipHit', i, -vn]); }
    }
    const sp = Math.hypot(b.vx, b.vy); if (sp > 95) { b.vx *= 95 / sp; b.vy *= 95 / sp; } this.stats.maxSpeed = Math.max(this.stats.maxSpeed, Math.min(sp, 95));
    // drain
    if (b.y < -0.4) { if (this.saveLeft > 0 && !this.saved) { this.saved = true; this.stats.saves++; this.events.push(['save']); this.ball = { x: this.L.plunger.x, y: this.L.plunger.y0 + T.r, vx: 0, vy: 0 }; this.inLane = true; this.saveLeft = 0; return; } this.drain(); }
  }
  drain() {
    const bonus = this.bonus * this.mult; this.score += bonus; this.events.push(['drain', this.ballNo, bonus]); this.mult = 1; this.lanesLit = [false, false, false];
    if (this.ballNo >= this.ballsTotal) { this.over = true; this.ball = null; this.events.push(['over', this.score]); } else this.newBall();
  }
}

/** Bot: flip a flipper when the ball is coming down onto it; launch with a good pull. */
export function botControl(tb, { skill = 0.8, r = Math.random, state = {} } = {}) {
  const b = tb.ball; if (!b) return;
  if (tb.inLane && Math.abs(b.vy) < 0.1 && b.x > 9.05) { state.wait = (state.wait || 0) + 1; if (state.wait > 30) { tb.launch(0.7 + r() * 0.3); state.wait = 0; } return; }
  tb.flip.forEach((f, i) => {
    const near = b.y < 3.9 && b.y > 1.3 && (i === 0 ? b.x < 4.7 + 0.3 : b.x > 4.6 - 0.3) && Math.abs(b.x - (f.px + f.side * 0.8)) < 1.3;
    state['c' + i] = Math.max(0, (state['c' + i] || 0) - 1 / 120);                     // a short rest after each flip, so a cradled ball rolls off and gets shot
    if (!state['h' + i] && !state['c' + i] && near && b.vy < 3 && r() < 0.35 + skill * 0.6) state['h' + i] = 0.16 + r() * 0.08;
    if (state['h' + i] > 0) { state['h' + i] -= 1 / 120; tb.setFlip(i, true); if (state['h' + i] <= 0) state['c' + i] = 0.22; } else { state['h' + i] = 0; tb.setFlip(i, false); }
  });
}
