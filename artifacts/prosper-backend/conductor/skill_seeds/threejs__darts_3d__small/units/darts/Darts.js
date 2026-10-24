// BULLSEYE: darts as pure logic. A regulation board (bull, outer bull, treble and double rings, the twenty numbered
// segments in their real order) that scores any point on its face; a throw from the oche that lands where it was
// aimed, plus the hand's sway at release, a power error that drops it low or lifts it high, and a skill-scaled
// scatter; the 501 (or 301) leg with double-out and busts, legs to win a match; and a bot that aims treble 20 down
// to a finish, then works a checkout to its favourite double. Units are metres on the board face, bull at (0, 0).

export const BOARD = { bull: 0.00635, outer: 0.0159, trebleIn: 0.099, trebleOut: 0.107, doubleIn: 0.162, doubleOut: 0.170, edge: 0.2255, oche: 2.37, height: 1.73 };
export const ORDER = [20, 1, 18, 4, 13, 6, 10, 15, 2, 17, 3, 19, 7, 16, 8, 11, 14, 9, 12, 5];   // clockwise from the top

export function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const gauss = (r) => Math.sqrt(-2 * Math.log(1 - r() * 0.999999)) * Math.cos(6.2832 * r());

/** What a dart at (x, y) scores: { pts, mult, num, label, double } (double = counts as a finishing double). */
export function score(x, y, o = BOARD) {
  const r = Math.hypot(x, y);
  if (r <= o.bull) return { pts: 50, mult: 2, num: 25, label: 'BULL', double: true };
  if (r <= o.outer) return { pts: 25, mult: 1, num: 25, label: '25', double: false };
  if (r > o.doubleOut) return { pts: 0, mult: 0, num: 0, label: 'MISS', double: false };
  const ang = (Math.atan2(x, y) * 180 / Math.PI + 360 + 9) % 360, num = ORDER[Math.floor(ang / 18)];
  const mult = r >= o.doubleIn ? 2 : r >= o.trebleIn && r <= o.trebleOut ? 3 : 1;
  return { pts: num * mult, mult, num, label: (mult === 3 ? 'T' : mult === 2 ? 'D' : 'S') + num, double: mult === 2 };
}
/** The centre of a target bed: 'T20', 'D16', 'S5' (the fat single, outside the treble), 'BULL', '25'. */
export function target(label, o = BOARD) {
  if (label === 'BULL') return { x: 0, y: 0 }; if (label === '25') return { x: 0, y: (o.bull + o.outer) / 2 };
  const kind = label[0], num = +label.slice(1), i = ORDER.indexOf(num), a = i * 18 * Math.PI / 180;
  const r = kind === 'T' ? (o.trebleIn + o.trebleOut) / 2 : kind === 'D' ? (o.doubleIn + o.doubleOut) / 2 : (o.trebleOut + o.doubleIn) / 2;
  return { x: Math.sin(a) * r, y: Math.cos(a) * r };
}

/** A throw: aim point, power 0..1 (0.5 ideal: under drops low, over flies high), sway offset already in the aim,
 *  scatter sigma in metres. Returns where it lands and the flight time for the animation. */
export function land(aim, { power = 0.5, sigma = 0.012, r = Math.random } = {}) {
  const dy = (power - 0.5) * 0.22;
  return { x: aim.x + gauss(r) * sigma, y: aim.y + dy + gauss(r) * sigma, t: 0.24 + (0.5 - Math.min(0.5, Math.abs(power - 0.5))) * 0.06 };
}
/** Hand sway at time t: a slow figure-of-eight that widens the longer the throw is held. */
export function sway(t, amp = 0.01, hold = 0) { const k = amp * (1 + Math.max(0, hold - 2.5) * 0.6); return { x: Math.sin(t * 1.3) * k + Math.sin(t * 3.7) * k * 0.3, y: Math.sin(t * 2.1 + 1) * k * 0.8 + Math.cos(t * 4.3) * k * 0.25 }; }

/** One player's leg of x01 with double-out: three darts a visit, a bust restores the visit's starting score. */
export class Leg {
  constructor(start = 501) { this.start = start; this.left = start; this.visit = []; this.visitStart = start; this.darts = 0; this.done = false; this.history = []; }
  /** Record a dart; returns 'ok', 'bust', 'win' or 'visit' (third dart of a visit landed without ending it). */
  throw(s) {
    if (this.done) return 'done'; this.darts++; this.visit.push(s); const after = this.left - s.pts;
    if (after < 0 || after === 1 || (after === 0 && !s.double)) { this.left = this.visitStart; this.history.push({ darts: this.visit, total: 0, bust: true }); this.visit = []; this.visitStart = this.left; return 'bust'; }
    this.left = after;
    if (after === 0) { this.done = true; this.history.push({ darts: this.visit, total: this.visitStart, bust: false }); this.visit = []; return 'win'; }
    if (this.visit.length === 3) { this.history.push({ darts: this.visit, total: this.visitStart - this.left, bust: false }); this.visit = []; this.visitStart = this.left; return 'visit'; }
    return 'ok';
  }
  get average() { const scored = this.start - this.left; return this.darts ? scored / this.darts * 3 : 0; }
}

/** The match: two players alternate visits, legs alternate who throws first, first to `legs` legs wins. */
export class Match {
  constructor({ start = 501, legs = 3 } = {}) { this.startScore = start; this.toWin = legs; this.won = [0, 0]; this.leg = 0; this.winner = null; this.newLeg(); this.totals = [{ pts: 0, darts: 0 }, { pts: 0, darts: 0 }]; }
  newLeg() { this.legs = [new Leg(this.startScore), new Leg(this.startScore)]; this.turn = this.leg % 2; this.dartInVisit = 0; }
  get current() { return this.legs[this.turn]; }
  /** Apply a dart for the player on turn; returns the leg's result and whether the turn passes. */
  dart(s) {
    if (this.winner !== null) return { res: 'done', pass: false };
    const L = this.current, before = L.left, res = L.throw(s); this.dartInVisit++;
    const t = this.totals[this.turn]; t.darts++; t.pts += before - L.left;   // a bust hands back the whole visit
    if (res === 'win') { this.won[this.turn]++; if (this.won[this.turn] >= this.toWin) this.winner = this.turn; return { res, pass: true, legOver: true }; }
    if (res === 'bust' || res === 'visit') { this.turn = 1 - this.turn; this.dartInVisit = 0; return { res, pass: true }; }
    return { res, pass: false };
  }
  nextLeg() { this.leg++; this.newLeg(); }
  average(p) { const t = this.totals[p]; return t.darts ? t.pts / t.darts * 3 : 0; }
}

// favourite finishing doubles, best first (they split well: a single leaves another double)
const FAV = [16, 20, 8, 12, 18, 10, 4, 2, 6, 14, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19];
/** One non-double dart worth exactly `n`: the fat single when it can, else a treble, else the bulls. */
function bedFor(n, trebles = true) { if (n < 1) return null; if (n <= 20) return 'S' + n; if (n === 25) return '25'; if (n === 50) return 'BULL'; if (trebles && n <= 60 && n % 3 === 0) return 'T' + n / 3; return null; }
/** What to aim at with `left` points to go and `darts` darts left in the visit. */
export function plan(left, darts = 3) {
  if (left <= 40 && left % 2 === 0) return 'D' + left / 2;
  if (left === 50) return 'BULL';
  if (left > 170) return 'T20';
  if (darts >= 2) for (const tr of [false, true]) for (const d of FAV) { const b = bedFor(left - 2 * d, tr); if (b) return b; }   // one dart (a single if any works), then a double
  if (darts >= 3) for (let n = 20; n >= 1; n--) { const rest = left - 3 * n; if (rest > 1 && FAV.some((d) => bedFor(rest - 2 * d))) return 'T' + n; }
  if (left > 60) return left % 2 === 1 && left < 100 ? 'T19' : 'T20';
  for (const d of FAV) { const n = left - 2 * d; if (n >= 1 && n <= 20) return 'S' + n; }              // set up a double for the next visit
  return 'T20';
}
/** Bot dart: aim at the planned bed with skill-scaled scatter (sigma in mm: pro ~8, pub ~31). */
export function botDart(left, darts, { skill = 0.7, r = Math.random } = {}) {
  const lab = plan(left, darts), t = target(lab), sigma = 0.0075 + (1 - skill) * 0.03;
  const p = land(t, { power: 0.5, sigma, r }); return { aim: lab, x: p.x, y: p.y, s: score(p.x, p.y) };
}
