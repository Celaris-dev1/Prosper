// Archery: tours and Olympic set matches between bot archers of different skill through the real ballistics, plus
// sight marks, wind drift, ring scoring and the set-point and shoot-off rules.
import { BOW, DISTANCES, Wind, Arrow, score, sightMark, windAim, sway, SetMatch, Tour, botShot, mulberry } from '../../conductor/skill_seeds/threejs__archery_3d__small/units/archery/Archery.js';

const out = { tours: [], matches: [], rules: {} };
for (const [name, skill] of [['pro', 1], ['club', 0.6], ['novice', 0.2]]) for (let k = 0; k < 4; k++) {
  const r = mulberry(100 + k), w = new Wind(2.5, r), t = new Tour();
  while (!t.done) { w.step(20); const sp = t.spot, th = botShot(sp.d, w.speed, { skill, r }), a = new Arrow({ ...th, wind: w.speed, dist: sp.d }).run(); t.add(score(a.hit, sp.face)); }
  out.tours.push({ bot: name, total: t.total, xs: t.xs, misses: t.arrows.filter((x) => !x.s).length });
}
for (let g = 0; g < 10; g++) {
  const r = mulberry(500 + g), w = new Wind(3, r), m = new SetMatch(70, 0.61), sk = [1, 0.9]; let n = 0;
  while (m.winner === null && n < 40) { w.step(8); const p = m.next(), th = botShot(70, w.speed, { skill: sk[p], r }); m.add(p, score(new Arrow({ ...th, wind: w.speed, dist: 70 }).run().hit, 0.61)); n++; }
  out.matches.push({ winner: m.winner, sets: m.sets, ends: m.ends.length, shootoff: m.shootoff, totals: m.ends });
}
const R = out.rules;
R.flight70 = +new Arrow({ pitch: sightMark(70), yaw: 0, dist: 70 }).run().t.toFixed(2);
R.marks = DISTANCES.map((d) => +(sightMark(d.d) * 57.3).toFixed(2));
R.centre = DISTANCES.map((d) => { const a = new Arrow({ pitch: sightMark(d.d), yaw: 0, dist: d.d }).run(); return score(a.hit, d.face).s; });
R.drift70 = +new Arrow({ pitch: sightMark(70), yaw: 0, wind: 3, dist: 70 }).run().hit.x.toFixed(3);
R.aimOff = (() => { const p = sightMark(70), y = windAim(70, 3, p); return score(new Arrow({ pitch: p, yaw: y, wind: 3, dist: 70 }).run().hit, 0.61).s; })();
R.weakDraw = (() => { const a = new Arrow({ pitch: sightMark(70), yaw: 0, draw: 0.7, dist: 70 }).run(); return a.hit ? +(a.hit.y - BOW.center).toFixed(2) : 'ground'; })();
R.rings = [0, 0.03, 0.065, 0.3, 0.6, 0.62].map((rr) => { const s = score({ x: rr, y: BOW.center }, 0.61); return s.s + (s.x ? 'X' : ''); });
R.sway = [0.2, 2, 3.5, 7].map((t) => { let m = 0; for (let k = 0; k < 60; k++) { const s = sway(t + k * 0.01); m = Math.max(m, Math.hypot(s.x, s.y)); } return +(m * 1000).toFixed(2); });
R.breath = +(Math.hypot(sway(6, { breath: 1 }).x, sway(6, { breath: 1 }).y) < Math.hypot(sway(6).x, sway(6).y));
{ const m = new SetMatch(); const s = (v) => ({ s: v, x: false, r: (10 - v) * 0.06 });
  for (const [a, b] of [[10, 9], [10, 9], [10, 9]]) { m.add(0, s(a)); m.add(1, s(b)); } R.endWin = m.sets.join('-');
  for (const v of [9, 9, 9]) { m.add(0, s(v)); m.add(1, s(v)); } R.tie = m.sets.join('-');
  const m2 = new SetMatch(); for (let e = 0; e < 5; e++) for (let i = 0; i < 3; i++) { m2.add(0, s(8)); m2.add(1, s(8)); }
  R.shootoff = m2.shootoff; m2.add(0, { s: 9, x: false, r: 0.08 }); m2.add(1, { s: 9, x: false, r: 0.07 }); R.shootoffWinner = m2.winner; }
console.log(JSON.stringify(out));
