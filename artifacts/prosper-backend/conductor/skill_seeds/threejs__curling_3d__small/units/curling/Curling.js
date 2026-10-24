// STONE COLD: curling as pure logic, in metres on the sheet. x runs across (side lines at ±2.375), y runs down the
// sheet from the near hog line where the stone is released (y = 0) past the far hog line (21.95) to the tee (28.35)
// and the back line (30.18). Stones slide with a small, steady friction and curl sideways in the direction they spin,
// more as they slow down; sweeping in front of a stone carries it further and straighter. Stones collide almost
// elastically (equal mass). The rules: a stone must clear the far hog line unless it hits a stone, stones over the
// back line or touching the sides are out, the free guard zone protects the opponent's guards for the first stones
// of an end, and after the last stone the team with the stone nearest the button scores one for each of its stones
// nearer than the opponent's nearest. The team without the hammer throws first; a team that scores gives up the hammer.
// The bot plans by simulating candidate draws, guards, taps, hits and peels on a copy of the sheet and judging the result.

export const S = { W: 2.375, HOG: 21.95, TEE: 28.35, BACK: 30.18, END: 31.9, HOUSE: 1.83, R12: 1.22, R4: 0.61, BUTTON: 0.15, r: 0.145, mu: 0.082, sweepMu: 0.88, curl: 0.0125, curlV: 0.35, sweepCurl: 0.55, e: 0.9, H: 1 / 60 };
export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const dist = (s) => Math.hypot(s.x, s.y - S.TEE);
export const inHouse = (s) => dist(s) - S.r <= S.HOUSE;
/** Free guard zone: past the far hog line, short of the tee line, not in the house. */
export const inFGZ = (s) => s.y - S.r >= S.HOG && s.y < S.TEE && !inHouse(s);

/** The straight-line speed that stops a stone (no sweep, no curl) at distance d. */
export const speedFor = (d, sweep = false) => Math.sqrt(2 * S.mu * (sweep ? S.sweepMu : 1) * d);

/** One step of every moving stone: friction, curl, collisions, out of play. Returns events. */
export function stepStones(stones, h, sweep = null) {
  const ev = [];
  for (const s of stones) {
    if (!s.live || !s.moving) continue;
    const sw = sweep && sweep === s, v = Math.hypot(s.vx, s.vy), a = S.mu * (sw ? S.sweepMu : 1);
    if (v <= a * h) { s.vx = s.vy = 0; s.moving = false; ev.push(['stop', s]); continue; }
    const ux = s.vx / v, uy = s.vy / v, lat = s.spin * S.curl / (v + S.curlV) * (sw ? S.sweepCurl : 1);
    // friction along the path, curl across it (clockwise spin curls to +x when moving +y)
    s.vx += (-ux * a + uy * lat) * h; s.vy += (-uy * a - ux * lat) * h;
    s.x += s.vx * h; s.y += s.vy * h; s.travel = (s.travel || 0) + v * h;
  }
  // collisions between stones (equal mass, a little energy lost)
  for (let i = 0; i < stones.length; i++) {
    const A = stones[i]; if (!A.live) continue;
    for (let j = i + 1; j < stones.length; j++) {
      const B = stones[j]; if (!B.live || (!A.moving && !B.moving)) continue;
      const dx = B.x - A.x, dy = B.y - A.y, d2 = dx * dx + dy * dy, D = 2 * S.r; if (d2 >= D * D || d2 < 1e-12) continue;
      const d = Math.sqrt(d2), nx = dx / d, ny = dy / d, rv = (A.vx - B.vx) * nx + (A.vy - B.vy) * ny, push = (D - d) / 2;
      A.x -= nx * push; A.y -= ny * push; B.x += nx * push; B.y += ny * push;
      if (rv > 0) {
        const j2 = rv * (1 + S.e) / 2; A.vx -= j2 * nx; A.vy -= j2 * ny; B.vx += j2 * nx; B.vy += j2 * ny;
        A.moving = B.moving = true; A.hit = B.hit = true; A.spin *= 0.3; B.spin = 0;
        ev.push(['clack', rv, (A.x + B.x) / 2, (A.y + B.y) / 2, A, B]);
      }
    }
  }
  for (const s of stones) {
    if (!s.live) continue;
    if (s.y - S.r > S.BACK || Math.abs(s.x) + S.r > S.W) { s.live = false; s.moving = false; ev.push(['out', s, s.y - S.r > S.BACK ? 'back' : 'side']); }
  }
  return ev;
}

/** Count the end: [team, points] for the team with the stone nearest the button, or [null, 0]. */
export function scoreEnd(stones) {
  const inH = stones.filter((s) => s.live && inHouse(s)).sort((a, b) => dist(a) - dist(b));
  if (!inH.length) return [null, 0];
  const t = inH[0].team; let n = 0; for (const s of inH) { if (s.team !== t) break; n++; }
  return [t, n];
}

const copyStones = (stones) => stones.map((s) => ({ ...s }));

export class Match {
  constructor({ ends = 3, stones = 6, seed = 1, fgz = 4, hammer = null } = {}) {
    this.ends = ends; this.perTeam = stones; this.fgz = fgz; this.r = mulberry(seed);
    this.score = [0, 0]; this.endScores = []; this.end = 0; this.hammer = hammer ?? (this.r() < 0.5 ? 0 : 1); this.over = false; this.winner = null; this.events = [];
    this.stats = { thrown: [0, 0], counted: [0, 0], hits: 0, outs: 0, buttons: [0, 0], blanks: 0, steals: [0, 0] };
    this.startEnd();
  }
  startEnd() { this.stones = []; this.shot = 0; this.flying = null; this.state = 'aim'; this.events.push(['end', this.end]); }
  /** Whose turn: the team without the hammer throws the even stones. */
  get turn() { return this.shot % 2 === 0 ? 1 - this.hammer : this.hammer; }
  stonesLeft(t) { let n = 0; for (let k = this.shot; k < this.perTeam * 2; k++) if ((k % 2 === 0 ? 1 - this.hammer : this.hammer) === t) n++; return n; }
  /** Release a stone: aim angle (radians from the centre line, + toward +x), speed in m/s, spin +1 clockwise / -1. */
  throw(angle, speed, spin) {
    if (this.state !== 'aim' || this.over) return null;
    const t = this.turn, s = { team: t, n: this.shot, x: 0, y: 0, vx: Math.sin(angle) * speed, vy: Math.cos(angle) * speed, spin: clamp(spin, -1, 1), live: true, moving: true, hit: false, travel: 0 };
    this.before = copyStones(this.stones); this.stones.push(s); this.flying = s; this.state = 'moving'; this.stats.thrown[t]++; this.events.push(['throw', t, s]);
    return s;
  }
  step(dt, sweep = false) {
    if (this.state !== 'moving') return;
    const n = Math.max(1, Math.round(dt / S.H));
    for (let k = 0; k < n && this.state === 'moving'; k++) {
      const ev = stepStones(this.stones, S.H, sweep ? this.flying : null);
      for (const e of ev) { if (e[0] === 'clack') this.stats.hits++; if (e[0] === 'out') this.stats.outs++; this.events.push(e); }
      if (!this.stones.some((s) => s.live && s.moving)) this.settle();
    }
  }
  settle() {
    const s = this.flying;
    // hog line: a thrown stone must clear the far hog line unless it struck a stone in play
    if (s.live && s.y - S.r < S.HOG && !s.hit) { s.live = false; this.events.push(['hogged', s]); }
    // free guard zone: an opponent's guard knocked out early puts everything back and removes the thrown stone
    if (this.shot < this.fgz) {
      const viol = this.before.some((b) => b.team !== s.team && b.live && inFGZ(b) && !this.stones.find((x) => x.n === b.n).live);
      if (viol) { this.stones = copyStones(this.before); s.live = false; this.stones.push({ ...s, live: false }); this.events.push(['fgz', s.team]); }
    }
    this.flying = null; this.shot++;
    if (this.shot >= this.perTeam * 2) return this.finishEnd();
    this.state = 'aim'; this.events.push(['next', this.turn]);
  }
  finishEnd() {
    const [t, n] = scoreEnd(this.stones); this.endScores.push([t === 0 ? n : 0, t === 1 ? n : 0]);
    if (t !== null) { this.score[t] += n; this.stats.counted[t] += n; if (t !== this.hammer) this.stats.steals[t] += n; const b = this.stones.filter((s) => s.live && dist(s) - S.r <= S.BUTTON && s.team === t).length; this.stats.buttons[t] += b; this.hammer = 1 - t; }
    else this.stats.blanks++;
    this.events.push(['scored', t, n, this.score.slice()]); this.end++; this.state = 'scored';
    if (this.end >= this.ends && this.score[0] !== this.score[1]) { this.over = true; this.winner = this.score[0] > this.score[1] ? 0 : 1; this.events.push(['over', this.winner]); }
  }
  /** After the scored pause: next end (or an extra end when tied). */
  nextEnd() { if (this.state === 'scored' && !this.over) { if (this.end >= this.ends) this.events.push(['extra', this.end]); this.startEnd(); } }
}

/** Simulate a throw on a copy of the stones (no sweep), honouring the free guard zone and hog rules. */
export function simulate(stones, team, shot, fgz, angle, speed, spin, maxT = 60) {
  const st = copyStones(stones), s = { team, n: shot, x: 0, y: 0, vx: Math.sin(angle) * speed, vy: Math.cos(angle) * speed, spin: clamp(spin, -1, 1), live: true, moving: true, hit: false };
  st.push(s);
  for (let t = 0; t < maxT; t += S.H) { stepStones(st, S.H); if (!st.some((x) => x.live && x.moving)) break; }
  if (s.live && s.y - S.r < S.HOG && !s.hit) s.live = false;
  if (shot < fgz && stones.some((b) => b.team !== team && b.live && inFGZ(b) && !st.find((x) => x.n === b.n).live)) { const back = copyStones(stones); back.push({ ...s, live: false }); return back; }
  return st;
}

/** Path of a thrown stone ignoring other stones (for the aiming guide). */
export function path(angle, speed, spin, sweep = false, upto = S.END) {
  const s = { x: 0, y: 0, vx: Math.sin(angle) * speed, vy: Math.cos(angle) * speed, spin: clamp(spin, -1, 1), live: true, moving: true }, pts = [[0, 0]];
  for (let t = 0, k = 0; t < 80 && s.moving && s.live && s.y < upto; t += S.H, k++) { stepStones([s], S.H, sweep ? s : null); if (k % 6 === 0) pts.push([s.x, s.y]); }
  pts.push([s.x, s.y]); return pts;
}

/** How good a sheet is for `team`: who holds shot and how many, stones in the house, guards, with stones still to come. */
export function judge(stones, team, { hammer, left = 0 } = {}) {
  const live = stones.filter((s) => s.live), inH = live.filter(inHouse).sort((a, b) => dist(a) - dist(b));
  let v = 0;
  if (inH.length) {
    const t = inH[0].team; let n = 0; for (const s of inH) { if (s.team !== t) break; n++; }
    const sign = t === team ? 1 : -1; v += sign * n * (left > 2 ? 0.7 : 1.0);
    v += sign * 0.4 * (1 - dist(inH[0]) / S.HOUSE);   // a stone on the button is hard to beat
    // a shot stone hidden behind a guard is worth more
    const g = live.find((s) => s.team === t && s !== inH[0] && s.y < dist(inH[0]) + S.TEE - 1 && Math.abs(s.x - inH[0].x) < 0.3 && s.y < inH[0].y - 0.3);
    if (g) v += sign * 0.3;
  }
  for (const s of inH) v += (s.team === team ? 0.18 : -0.18);
  for (const s of live) if (inFGZ(s) && Math.abs(s.x) < 1.2) v += (s.team === team ? 1 : -1) * (hammer === team ? 0.03 : 0.1) * (left > 3 ? 1 : 0.3);
  // with the hammer and nothing in the house late, a blank keeps the hammer: mild preference for a clean sheet
  if (hammer === team && left <= 2 && !inH.length) v += 0.25;
  return v;
}

/** Candidate shots: draws across the house, guards, and taps, hits and peels aimed at each stone, with both spins. */
export function candidates(stones) {
  const out = [], draw = speedFor(S.TEE), guard = speedFor(S.HOG + 3.2);
  for (const spin of [1, -1]) {
    for (let tx = -1.6; tx <= 1.61; tx += 0.2) {
      for (const [w, kind] of [[guard, 'guard'], [speedFor(S.TEE - 1.2), 'draw'], [draw, 'draw'], [speedFor(S.TEE + 1.1), 'draw']]) {
        // curl pushes the stone toward +x for spin +1, so aim the other way by roughly the curl
        const off = spin * (kind === 'guard' ? 0.55 : 1.0); out.push({ angle: Math.atan2(tx - off, kind === 'guard' ? S.HOG + 3.2 : S.TEE), speed: w, spin, kind });
      }
    }
    for (const s of stones) {
      if (!s.live) continue;
      for (const [w, kind, off] of [[speedFor(s.y + 1.6), 'tap', 0.55], [2.9, 'hit', 0.12], [3.6, 'peel', 0.06]]) for (const dx of [-0.1, 0, 0.1]) out.push({ angle: Math.atan2(s.x + dx - spin * off, s.y), speed: w, spin, kind, target: s.n });
    }
  }
  return out;
}

/** Bot: pick the best simulated shot (lower skill picks from a looser shortlist), then miss by a skill-scaled amount. */
export function botShot(m, team, { skill = 0.7, r = Math.random } = {}) {
  const left = m.stonesLeft(team) - 1, cand = candidates(m.stones);
  const scored = cand.map((c) => ({ c, v: judge(simulate(m.stones, team, m.shot, m.fgz, c.angle, c.speed, c.spin), team, { hammer: m.hammer, left }) })).sort((a, b) => b.v - a.v);
  const k = Math.max(1, Math.round(1 + (1 - skill) * 6)), pick = scored[Math.floor(r() * Math.min(k, scored.length))];
  const g = () => (r() + r() + r() - 1.5) / 1.5, ea = (0.002 + (1 - skill) * 0.012) * g(), ew = (0.008 + (1 - skill) * 0.07) * g();
  return { angle: pick.c.angle + ea, speed: pick.c.speed * (1 + ew), spin: pick.c.spin, kind: pick.c.kind, plan: pick.c, value: pick.v };
}

/** Bot sweeping: sweep while the stone is predicted to stop short of where the plan wanted it (draws and guards). */
export function botSweep(m, plan) {
  const s = m.flying; if (!s || !plan || plan.kind === 'hit' || plan.kind === 'peel') return false;
  const v = Math.hypot(s.vx, s.vy), stopIn = v * v / (2 * S.mu), wantY = plan.kind === 'guard' ? S.HOG + 3.2 : plan.kind === 'tap' ? (m.stones.find((x) => x.n === plan.target)?.y ?? S.TEE) - 0.3 : S.TEE;
  return s.y + stopIn * (s.vy / Math.max(1e-6, v)) < wantY - 0.25;
}
