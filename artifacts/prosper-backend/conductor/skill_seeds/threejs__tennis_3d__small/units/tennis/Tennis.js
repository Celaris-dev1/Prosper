// CENTRE COURT: tennis as pure logic, in metres on a regulation singles court. x runs across (sidelines at ±4.115),
// z along the court (net at 0, your baseline at +11.885, the rival's at -11.885), y up. The ball flies under gravity
// with spin folded in (topspin dips harder and kicks off the bounce, slice floats and skids), bounces, clips or
// stops in the sagging net. Shots are solved to land on a target and clear the net; the hitter's timing scatters
// the target. Rules: serve into the diagonal box (faults, double faults, lets), one bounce or a volley, out, net, the
// second bounce; scoring through deuce and advantage, games, sets and a tiebreak. A bot runs to where the ball will
// be and plays drives, lobs and drop shots with skill-scaled error.

export const COURT = { L: 11.885, W: 4.115, service: 6.40, net: 0.914, post: 1.07, alley: 1.37, g: 9.81, r: 0.0335 };
export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = (r) => { let u = 0, v = 0; while (u === 0) u = r(); v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); };
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

/** Net height at x: 0.914 m at the centre strap rising to 1.07 m at the posts. */
export function netHeight(x) { const k = clamp(Math.abs(x) / (COURT.W + 0.914), 0, 1); return COURT.net + (COURT.post - COURT.net) * k * k; }
export const gEff = (spin) => COURT.g * (1 + 0.35 * spin);
export function inCourt(x, z, slack = 0.03) { return Math.abs(x) <= COURT.W + slack && Math.abs(z) <= COURT.L + slack; }
/** The service box diagonal from a server standing at serverX on side (+1 your end, -1 the rival's). */
export function inBox(x, z, side, serverX, slack = 0.03) { const sx = -Math.sign(serverX || 1); return z * -side >= -slack && z * -side <= COURT.service + slack && x * sx >= -slack && x * sx <= COURT.W + slack; }

export const DRAG = 0.009;
function closed(p, tx, tz, speed, spin, clear) {
  const dx = tx - p[0], dz = tz - p[2], d = Math.hypot(dx, dz), g = gEff(spin), y0 = p[1] - COURT.r; let T = Math.max(0.15, d / speed);
  for (let i = 0; i < 80; i++) {
    const vy = (-y0 + 0.5 * g * T * T) / T, vz = dz / T, vx = dx / T;
    const tn = Math.abs(vz) > 1e-6 ? -p[2] / vz : -1;
    if (tn <= 0 || tn >= T) return [vx, vy, vz];
    const yn = p[1] + vy * tn - 0.5 * g * tn * tn, xn = p[0] + vx * tn;
    if (yn >= netHeight(xn) + clear) return [vx, vy, vz];
    T *= 1.04;
  }
  const vy = (-y0 + 0.5 * g * T * T) / T; return [dx / T, vy, dz / T];
}
/** Fly a ball (with drag) to its first bounce: where it lands and how far it cleared the net (negative: into it). */
export function flight(p0, v0, spin) {
  const p = [...p0], v = [...v0], g = gEff(spin), h = 1 / 240; let netGap = Infinity;
  for (let i = 0; i < 2400; i++) {
    const pz = p[2], s = Math.hypot(v[0], v[1], v[2]), f = 1 - DRAG * s * h; v[0] *= f; v[1] *= f; v[2] *= f; v[1] -= g * h;
    p[0] += v[0] * h; p[1] += v[1] * h; p[2] += v[2] * h;
    if ((pz > 0) !== (p[2] > 0)) netGap = Math.min(netGap, p[1] - netHeight(p[0]));
    if (p[1] <= COURT.r) return { x: p[0], z: p[2], netGap, t: i * h };
  }
  return { x: p[0], z: p[2], netGap, t: 10 };
}
/** Velocity that takes the ball from p to land at (tx, tz) at about speed, clearing the net by `clear` (drag included). */
export function solve(p, tx, tz, speed, spin = 0, clear = 0.2) {
  let ax = tx, az = tz, c = clear, v = closed(p, ax, az, speed, spin, c);
  for (let i = 0; i < 8; i++) {
    const f = flight(p, v, spin), ex = tx - f.x, ez = tz - f.z;
    const netShort = f.netGap < clear && Math.sign(tz) !== Math.sign(p[2]);
    if (Math.abs(ex) < 0.03 && Math.abs(ez) < 0.03 && !netShort) break;
    ax += ex; az += ez; if (netShort) c += (clear - f.netGap) + 0.02;
    v = closed(p, ax, az, speed, spin, c);
  }
  return v;
}

/** How each surface takes the bounce: grass skids low and fast, clay sits up and slows, hard is in between. */
export const SURF = { grass: { keep: 0.68, rest: 0.64 }, clay: { keep: 0.55, rest: 0.78 }, hard: { keep: 0.62, rest: 0.72 } };

/** Ball flight: step returns ['bounce', x, z] and ['net'] events. */
export class Ball {
  constructor(surf = SURF.hard) { this.p = [0, 1, 0]; this.v = [0, 0, 0]; this.spin = 0; this.live = false; this.held = true; this.keep = surf.keep; this.rest = surf.rest; }
  set(p, v, spin = 0) { this.p = [...p]; this.v = [...v]; this.spin = spin; this.live = true; this.held = false; }
  step(h, ev) {
    if (this.held) return;
    const p = this.p, v = this.v, pz = p[2];
    const sp = Math.hypot(v[0], v[1], v[2]), f = 1 - DRAG * sp * h; v[0] *= f; v[1] *= f; v[2] *= f;
    v[1] -= gEff(this.spin) * h; p[0] += v[0] * h; p[1] += v[1] * h; p[2] += v[2] * h;
    // the net: crossing z = 0 below the tape
    if ((pz > 0) !== (p[2] > 0) && Math.abs(p[0]) < COURT.W + 0.914 + 0.1) {
      const nh = netHeight(p[0]);
      if (p[1] < nh + COURT.r) {
        if (p[1] > nh - 0.05 && Math.abs(v[2]) > 3) { v[1] = Math.abs(v[1]) * 0.3 + 1.2; v[2] *= 0.35; v[0] *= 0.6; ev.push(['cord']); }   // clips the tape and dribbles over
        else { p[2] = pz > 0 ? 0.05 : -0.05; v[2] *= -0.12; v[0] *= 0.3; v[1] *= 0.3; ev.push(['net']); }
      }
    }
    if (p[1] < COURT.r && v[1] < 0) {
      p[1] = COURT.r; const vin = -v[1]; v[1] = vin * (vin > 1.2 ? this.rest : 0); const keep = this.keep + 0.1 * this.spin; v[0] *= keep; v[2] *= keep; this.spin *= 0.4;
      if (vin > 1.2) ev.push(['bounce', p[0], p[2]]); else { v[0] *= 0.98; v[2] *= 0.98; }
    }
  }
}

/** Points, games, sets, tiebreak. Player 0 is you, 1 the rival. */
export class Match {
  constructor({ sets = 1, games = 6, server = 0 } = {}) { this.setsToWin = Math.ceil(sets / 2) || 1; this.gamesTo = games; this.sets = [0, 0]; this.games = [0, 0]; this.points = [0, 0]; this.tb = false; this.server = server; this.tbFirst = server; this.winner = null; this.history = []; this.setScores = []; }
  /** Award a point; returns what it completed: 'point' | 'game' | 'set' | 'match'. */
  point(i) {
    if (this.winner !== null) return 'match';
    const j = 1 - i; this.points[i]++;
    const p = this.points, need = this.tb ? 7 : 4;
    if (p[i] >= need && p[i] - p[j] >= 2) return this._game(i);
    if (this.tb && (p[0] + p[1]) % 2 === 1) this.server = 1 - this.server;   // tiebreak: change after the first point, then every two
    return 'point';
  }
  _game(i) {
    const j = 1 - i; this.games[i]++; this.points = [0, 0];
    const g = this.games, N = this.gamesTo;
    if (this.tb || (g[i] >= N && g[i] - g[j] >= 2)) {
      this.sets[i]++; this.setScores.push([...g]); this.games = [0, 0]; const wasTb = this.tb; this.tb = false;
      if (wasTb) this.server = 1 - this.tbFirst; else this.server = 1 - this.server;
      if (this.sets[i] >= this.setsToWin) { this.winner = i; return 'match'; }
      return 'set';
    }
    if (g[0] === N && g[1] === N) { this.tb = true; this.server = 1 - this.server; this.tbFirst = this.server; return 'game'; }
    this.server = 1 - this.server; return 'game';
  }
  /** Which court the server serves from: true for the deuce (right-hand) court. */
  deuceSide() { return (this.points[0] + this.points[1]) % 2 === 0; }
  callText(names = ['YOU', 'RIVAL']) {
    const [a, b] = this.points;
    if (this.tb) return `${a}-${b}`;
    const W = ['0', '15', '30', '40'];
    if (a >= 3 && b >= 3) { if (a === b) return 'DEUCE'; return `ADV ${names[a > b ? 0 : 1]}`; }
    const s = this.server; const sv = s === 0 ? [a, b] : [b, a];
    return `${W[sv[0]]}-${W[sv[1]]}`.replace('0-0', 'LOVE ALL').replace(/^(15|30|40)-\1$/, '$1 ALL').replace(/\b0\b/g, 'LOVE');
  }
  isBreakPoint() { const r = 1 - this.server, p = this.points; return !this.tb && p[r] >= 3 && p[r] > p[this.server]; }
  isSetPoint(i) { const p = this.points, g = this.games, j = 1 - i; if (this.tb) return p[i] >= 6 && p[i] > p[j]; return (p[i] >= 3 && p[i] > p[j]) && g[i] + 1 >= this.gamesTo && g[i] + 1 - g[j] >= 2; }
}

/**
 * A rally controller for two players. players[i] = { x, z, side } (side +1 your end, -1 the rival's).
 * state: 'serve' (server holds the ball) | 'toss' | 'rally' | 'dead' | 'over'.
 */
export class Rally {
  constructor({ sets = 1, games = 6, server = 0, seed = 1, speed = 1, surface = 'hard' } = {}) {
    this.surf = SURF[surface] || SURF.hard; this.m = new Match({ sets, games, server }); this.r = mulberry(seed); this.ball = new Ball(this.surf); this.speed = speed;
    this.players = [{ x: 0, z: COURT.L + 0.5, side: 1, vx: 0, vz: 0 }, { x: 0, z: -COURT.L - 0.5, side: -1, vx: 0, vz: 0 }];
    this.events = []; this.t = 0; this.stats = { rallies: 0, shots: 0, longest: 0, aces: [0, 0], doubles: [0, 0], winners: [0, 0], errors: [0, 0], faults: 0, lets: 0, nets: 0, outs: 0, volleys: 0 };
    this.startPoint();
  }
  get server() { return this.m.server; }
  startPoint(second = false) {
    const s = this.m.server, P = this.players, deuce = this.m.deuceSide(); this.second = second;
    for (const [i, p] of P.entries()) {
      const side = p.side; p.vx = p.vz = 0;
      if (i === s) { p.x = (deuce ? 1 : -1) * side * 0.9; p.z = side * (COURT.L + 0.5); }
      else { p.x = -(deuce ? 1 : -1) * P[s].side * 2.3; p.z = side * (COURT.L + 0.6); }
    }
    this.serverX = P[s].x; this.state = 'serve'; this.ball.held = true; this.ball.live = false; this.lastHitter = -1; this.bounces = 0; this.serveBall = true; this.shots = 0; this.deadT = 0; this.hitT = 0;
    this.ball.p = [P[s].x + P[s].side * -0.25, 1.0, P[s].z - P[s].side * 0.3];
  }
  /** Throw the ball up to serve. */
  toss() { if (this.state !== 'serve') return false; const s = this.players[this.m.server]; this.serverX = s.x; this.ball.set([s.x - s.side * 0.2, 1.05, s.z - s.side * 0.35], [0, 6.3, 0]); this.state = 'toss'; this.events.push(['toss', this.m.server]); return true; }
  /** Strike the serve: aim -1 (down the T) .. 1 (wide); q 0..1 quality of the contact (best at the top of the toss). */
  serve({ aim = 0, q = 0.8, power = 1 } = {}) {
    if (this.state !== 'toss') return false; const s = this.m.server, P = this.players[s], b = this.ball, r = this.r;
    const first = !this.second, sx = -Math.sign(this.serverX || 1), side = P.side;
    const tx = sx * (0.45 + (aim + 1) / 2 * (COURT.W - 1.3)), tz = -side * (COURT.service - 0.7 - r() * 0.6);
    const pw = first ? clamp(power, 0.3, 1) : 0.55, sig = first ? 0.18 + (1 - q) * 1.1 + pw * 0.35 : 0.12 + (1 - q) * 0.5;
    const ex = tx + gauss(r) * sig, ez = tz + gauss(r) * sig * 1.2;
    const speed = (first ? 30 + 20 * pw * (0.7 + 0.3 * q) : 26) * this.speed, spin = first ? 0.2 : 0.8;
    const p = [b.p[0], Math.max(2.3, b.p[1] + 0.25), P.z - side * 0.45];
    b.set(p, solve(p, ex, ez, speed, spin, 0.04 + (1 - q) * -0.25), spin);
    this.state = 'rally'; this.lastHitter = s; this.bounces = 0; this.serveBall = true; this.shots = 1; this.stats.shots++; this.hitT = 0;
    this.events.push(['serve', s, speed, first]); return true;
  }
  /** Can player i strike the ball now? Returns { d, h, front } or null. */
  reach(i) {
    if (this.state !== 'rally' || this.lastHitter === i || this.lastHitter === -1) return null;
    const p = this.players[i], b = this.ball.p;
    if (Math.sign(b[2]) !== p.side) return null;
    if (this.serveBall && this.bounces === 0) return null;   // the serve must bounce
    if (this.bounces > 1) return null;
    const dx = b[0] - p.x, dz = b[2] - p.z, d = Math.hypot(dx, dz);
    if (d > 1.65 || b[1] > 2.5 || b[1] < 0.08) return null;
    return { d, h: b[1], dx, front: -dz * p.side };
  }
  /** Player i strikes: type 'drive' | 'lob' | 'drop' | 'slice'; aim -1 (their left) .. 1 (their right); q 0..1. */
  hit(i, { type = 'drive', aim = 0, q = 0.8, power = 1 } = {}) {
    const rc = this.reach(i); if (!rc) return false;
    const p = this.players[i], b = this.ball, r = this.r, side = p.side, volley = this.bounces === 0;
    const right = side;                                                    // a player facing the net has +x on their right at your end, -x at the rival's
    let tx = clamp(aim, -1, 1) * right * (COURT.W - 0.75), tz, speed, spin, clear;
    if (type === 'lob') { tz = -side * (COURT.L - 2.4); speed = 13; spin = 0.3; clear = 2.6; }
    else if (type === 'drop') { tz = -side * 2.4; speed = 9; spin = -0.5; clear = 0.12; tx *= 0.7; }
    else if (type === 'slice') { tz = -side * (COURT.L - 3.6); speed = 19; spin = -0.4; clear = 0.3; }
    else { tz = -side * (COURT.L - 3.2); speed = (20 + 9 * clamp(power, 0, 1)) * (0.8 + 0.2 * q); spin = 1; clear = 0.28; }
    if (volley) { speed *= 0.85; clear *= 0.6; }
    let sig = 0.3 + (1 - q) * 2.3 + (type === 'drive' ? power * 0.25 : 0);
    if (q < 0.12) { tx = (r() - 0.5) * 14; tz = -side * (r() * 16 - 2); speed = 11; sig = 1.5; this.events.push(['mishit', i]); }   // framed it
    const ex = tx + gauss(r) * sig, ez = tz + gauss(r) * sig * 1.3;
    const from = [b.p[0], Math.max(0.35, b.p[1]), b.p[2]];
    b.set(from, solve(from, ex, ez, speed * this.speed, spin, clear * (0.4 + 0.6 * q) + (q - 0.5) * 0.1), spin);
    this.lastHitter = i; this.bounces = 0; this.serveBall = false; this.shots++; this.stats.shots++; this.hitT = 0; if (volley) this.stats.volleys++;
    this.events.push(['hit', i, type, speed, volley, rc.front < 0 ? 'backhand' : rc.dx * side >= 0 ? 'forehand' : 'backhand']); return true;
  }
  _end(winner, why) {
    if (this.state === 'dead' || this.state === 'over') return;
    const loser = 1 - winner; this.stats.rallies++; this.stats.longest = Math.max(this.stats.longest, this.shots);
    if (why === 'ace') this.stats.aces[winner]++; if (why === 'double') this.stats.doubles[loser]++; if (why === 'winner') this.stats.winners[winner]++; if (why === 'out' || why === 'net') this.stats.errors[loser]++;
    const res = this.m.point(winner); this.state = res === 'match' ? 'over' : 'dead'; this.deadT = 0; this.events.push(['point', winner, why, res, this.shots]);
  }
  step(dt) {
    if (this.state === 'over') return;
    const h = dt / Math.max(1, Math.ceil(dt / (1 / 240))), n = Math.round(dt / h);
    for (let k = 0; k < n; k++) this._sub(h);
    this.t += dt;
  }
  _sub(h) {
    this.hitT += h;
    if (this.state === 'dead') { this.deadT += h; this.ball.step(h, []); return; }
    if (this.state === 'serve') return;
    const ev = []; this.ball.step(h, ev); const b = this.ball.p;
    if (this.state === 'toss') { if (b[1] < 1.0 && this.ball.v[1] < 0) { this.state = 'serve'; this.ball.held = true; this.events.push(['retoss']); } return; }
    for (const e of ev) {
      if (e[0] === 'net') { this.stats.nets++; this.events.push(['net']); }
      if (e[0] === 'cord') this.events.push(['cord']);
      if (e[0] !== 'bounce') continue;
      const [, x, z] = e, hitter = this.lastHitter, recv = 1 - hitter, hs = this.players[hitter].side; this.bounces++; this.events.push(['bounce', x, z]);
      if (this.bounces === 1) {
        if (this.serveBall) {
          const touched = this._netTouched; this._netTouched = false;
          if (Math.sign(z) === -hs && inBox(x, z, hs, this.serverX)) { if (touched) { this.stats.lets++; this.events.push(['let']); this.state = 'dead'; this.deadT = 0; this._let = true; } }
          else { this.stats.faults++; this.events.push(['fault', this.second ? 2 : 1, x, z]); if (this.second) this._end(recv, 'double'); else { this.state = 'dead'; this.deadT = 0; this._fault = true; } }
        } else if (Math.sign(z) !== -hs || !inCourt(x, z)) { if (Math.sign(z) === -hs) this.stats.outs++; this._end(recv, Math.sign(z) === -hs ? 'out' : 'net'); }
      } else if (this.bounces === 2) { this._end(hitter, this.serveBall && this.shots === 1 ? 'ace' : 'winner'); }
    }
    if (ev.some((e) => e[0] === 'net' || e[0] === 'cord') && this.serveBall) this._netTouched = true;
    // a ball hit out on the full that sails away without bouncing in, or one stuck in the net
    if (this.state === 'rally' && (Math.abs(b[2]) > COURT.L + 9 || Math.abs(b[0]) > 14)) { if (this.bounces === 1) this._end(this.lastHitter, this.serveBall ? 'ace' : 'winner'); else this._end(1 - this.lastHitter, 'out'); }
    if (this.state === 'rally' && Math.abs(b[2]) < 0.2 && Math.hypot(this.ball.v[0], this.ball.v[2]) < 0.5 && b[1] < 0.2) this._end(1 - this.lastHitter, 'net');
  }
  /** After a dead ball: next serve, second serve or the next point. Returns true when a new point starts. */
  next() {
    if (this.state !== 'dead') return false;
    if (this._fault) { this._fault = false; this.startPoint(true); return true; }
    if (this._let) { this._let = false; this.startPoint(this.second); return true; }
    this.startPoint(false); return true;
  }
  /** Where player i should stand to meet the ball: the first point after a legal bounce (or a volley) at a good height. */
  intercept(i, maxT = 3) {
    const p = this.players[i]; if (this.state !== 'rally' || this.lastHitter === i) return null;
    const sim = new Ball(this.surf); sim.set(this.ball.p, this.ball.v, this.ball.spin); let bounces = this.bounces, best = null, t = 0;
    for (; t < maxT; t += 1 / 120) {
      const ev = []; sim.step(1 / 120, ev); if (ev.some((e) => e[0] === 'net')) return null; for (const e of ev) if (e[0] === 'bounce') bounces++;
      if (bounces > 1) break;
      const s = sim.p; if (Math.sign(s[2]) !== p.side) continue;
      const ok = bounces === 1 ? s[1] > 0.45 && s[1] < 1.5 && sim.v[1] < 2 : (!this.serveBall && Math.abs(s[2]) < 4 && s[1] > 0.5 && s[1] < 2.0);
      if (ok) { best = { x: s[0], z: s[2], t, y: s[1] }; if (bounces === 1) break; }
    }
    return best;
  }
}

/** Bot for player i: positioning, serving and shot choice. Call every step with dt. */
export function bot(R, i, { skill = 0.7, state = {}, dt = 1 / 60 } = {}) {
  const p = R.players[i], r = R.r, sp = (4.3 + 1.9 * skill) * Math.sqrt(R.speed);
  const moveTo = (x, z, speed = sp) => { const dx = x - p.x, dz = z - p.z, d = Math.hypot(dx, dz); const s = Math.min(speed, d / dt); p.vx = d > 0.02 ? dx / d * s : 0; p.vz = d > 0.02 ? dz / d * s : 0; p.x += p.vx * dt; p.z += p.vz * dt; clampPlayer(p); };
  if (R.state === 'serve' && R.server === i) { state.wait = (state.wait || 0) + dt; if (state.wait > 0.8) { R.toss(); state.wait = 0; } return; }
  if (R.state === 'toss' && R.server === i) { if (R.ball.v[1] < 0.4 && R.ball.p[1] > 2.4) R.serve({ aim: r() * 2 - 1, q: clamp(0.55 + 0.45 * skill + gauss(r) * 0.1, 0, 1), power: R.second ? 0.5 : 0.75 + 0.25 * r() }); return; }
  if (R.state !== 'rally') { state.react = 0; return; }
  if (R.lastHitter === i) { state.react = 0; state.plan = null; moveTo(clamp(-R.ball.p[0] * 0.25, -1.5, 1.5) * 0 + 0, p.side * (COURT.L + 0.6)); return; }   // recover to the middle of the baseline
  state.react = (state.react || 0) + dt; if (state.react < 0.12 + (1 - skill) * 0.3) return;
  if (!state.plan || (state.replan = (state.replan || 0) + dt) > 0.25) { state.replan = 0; state.plan = R.intercept(i); state.err = state.err ?? gauss(r) * (1 - skill) * 0.5; }
  const pl = state.plan;
  if (pl) moveTo(pl.x - p.side * 0.55 + state.err * 0.4, pl.z + p.side * 0.25);
  const rc = R.reach(i);
  if (rc && (rc.d < 0.95 || (state.react > 0.2 && rc.d < 1.4 && (R.ball.v[2] * p.side > 0 ? Math.abs(R.ball.p[2] - p.z) < 0.5 : true)))) {
    const opp = R.players[1 - i], oppAtNet = Math.abs(opp.z) < 5, roll = r();
    const type = oppAtNet && roll < 0.35 ? 'lob' : roll < 0.07 + 0.03 * skill ? 'drop' : roll < 0.2 ? 'slice' : 'drive';
    const aim = clamp(-Math.sign(opp.x * p.side || (r() - 0.5)) * (0.3 + r() * (0.5 + 0.4 * skill)), -1, 1), inSp = Math.hypot(R.ball.v[0], R.ball.v[2]);
    const q = clamp(0.5 + 0.5 * skill - rc.d * 0.12 - Math.max(0, inSp - 22) * 0.025 * (1.2 - skill) + gauss(r) * 0.12 * (1.3 - skill), 0.05, 1);
    R.hit(i, { type, aim, q, power: 0.4 + 0.6 * skill * (0.5 + 0.5 * r()) }); state.plan = null; state.err = null; state.react = 0;
  }
}
export function clampPlayer(p) { p.x = clamp(p.x, -COURT.W - 3, COURT.W + 3); p.z = p.side > 0 ? clamp(p.z, 0.6, COURT.L + 5) : clamp(p.z, -COURT.L - 5, -0.6); }
