// Darts: whole 501 legs and matches by bots of different skill through the real board scoring and checkout planner,
// plus segment and ring scoring, bed centres, busts and double-out, power and scatter, and the planner's finishes.
import { BOARD, ORDER, score, target, land, sway, Leg, Match, plan, botDart, mulberry } from '../../conductor/skill_seeds/threejs__darts_3d__small/units/darts/Darts.js';

const out = { legs: [], matches: [], rules: {} };
for (const [name, skill] of [['pro', 1], ['club', 0.6], ['pub', 0.2]]) for (let k = 0; k < 12; k++) {
  const r = mulberry(11 + k * 7 + name.length), L = new Leg(501); let n = 0;
  while (!L.done && n < 300) { const d = botDart(L.left, 3 - L.visit.length, { skill, r }); L.throw(d.s); n++; }
  out.legs.push({ bot: name, darts: L.darts, done: L.done, avg: +L.average.toFixed(1), busts: L.history.filter((h) => h.bust).length });
}
for (let k = 0; k < 10; k++) {
  const r = mulberry(500 + k), m = new Match({ start: 501, legs: 2 }), sk = [0.9, 0.5]; let n = 0;
  while (m.winner === null && n < 2000) { const L = m.current, d = botDart(L.left, 3 - L.visit.length, { skill: sk[m.turn], r }); const res = m.dart(d.s); if (res.legOver && m.winner === null) m.nextLeg(); n++; }
  out.matches.push({ winner: m.winner, won: m.won, avg: [m.average(0), m.average(1)].map((v) => +v.toFixed(1)) });
}
const R = out.rules;
R.labels = [[0, 0], [0, 0.012], [0, 0.103], [0, 0.166], [0, 0.13], [0, 0.2], [0.103, 0], [-0.103, 0], [0, -0.103]].map(([x, y]) => score(x, y).label);
R.centres = ['T20', 'D16', 'S5', 'T19', 'BULL', '25', 'D20', 'S11'].map((l) => { const t = target(l); return score(t.x, t.y).label; });
R.allBeds = ORDER.every((n) => score(target('T' + n).x, target('T' + n).y).pts === 3 * n && score(target('D' + n).x, target('D' + n).y).pts === 2 * n);
{ const L = new Leg(40); R.badFinish = L.throw(score(...Object.values(target('S20')))) === 'ok' && L.throw(score(...Object.values(target('S20')))) === 'bust' && L.left === 40; }
{ const L = new Leg(40); R.doubleOut = L.throw(score(...Object.values(target('D20')))); }
{ const L = new Leg(32); L.throw(score(...Object.values(target('S16')))); R.leaveOne = [L.throw(score(...Object.values(target('S15')))), L.left]; }
{ const L = new Leg(501); for (let i = 0; i < 9; i++) L.throw(score(...Object.values(target(i < 6 ? 'T20' : i < 7 ? 'T20' : i < 8 ? 'T19' : 'D12')))); R.nineDarter = [L.done, L.darts]; }
{ const r = mulberry(4); const s = (p) => { let a = 0; for (let i = 0; i < 200; i++) a += land({ x: 0, y: 0 }, { power: p, sigma: 0, r }).y; return +(a / 200).toFixed(3); }; R.powerDrop = [s(0.2), s(0.5), s(0.8)]; }
{ const a = sway(1, 0.01, 0), b = sway(1, 0.01, 6); R.swayGrows = Math.hypot(b.x, b.y) > Math.hypot(a.x, a.y) * 1.5; }
R.plans = Object.fromEntries([[501, 3], [170, 3], [100, 3], [100, 1], [81, 3], [61, 2], [50, 1], [40, 1], [39, 1], [36, 2], [3, 2], [167, 3]].map(([l, d]) => [`${l}/${d}`, plan(l, d)]));
console.log(JSON.stringify(out));
