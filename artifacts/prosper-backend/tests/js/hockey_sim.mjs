// Air hockey: bot-vs-bot matches through the puck physics, rails, mallets and goals, plus checks of the goal slot,
// rail bounce, mallet strike, mallets held to their halves, and the crossing predictor with bank shots.
import { T, Table, bot, crossX, rails, mulberry } from '../../conductor/skill_seeds/threejs__airhockey_3d__small/units/hockey/Hockey.js';

const out = { matches: [], rules: {} };
for (const [a, b, n] of [[0.9, 0.9, 4], [0.9, 0.35, 4], [0.35, 0.9, 4], [0.6, 0.6, 3]]) for (let k = 0; k < n; k++) {
  const tb = new Table({ to: 7, seed: 5 + k * 3 + Math.round(a * 10) }), r = mulberry(80 + k), st = [{}, {}]; let t = 0, escaped = 0, crossed = 0;
  while (!tb.over && t < 900) { bot(tb, 0, { skill: a, r, state: st[0] }); bot(tb, 1, { skill: b, r, state: st[1] }); tb.step(1 / 60); t += 1 / 60; const p = tb.puck; if ((Math.abs(p.x) > T.W + 0.01 || Math.abs(p.z) > T.L + 0.25) && !tb.over) escaped++; if (tb.m[0].z < 0 || tb.m[1].z > 0) crossed++; tb.events.length = 0; }
  out.matches.push({ a, b, score: tb.score, winner: tb.winner, t: +t.toFixed(0), escaped, crossed, ...tb.stats, goals: tb.stats.goals.length, maxSpeed: +tb.stats.maxSpeed.toFixed(2) });
}
const R = out.rules;
{ const tb = new Table(); tb.pause = 0; tb.puck = { x: 0.05, z: -1.0, vx: 0, vz: -3 }; tb.m[1].x = tb.m[1].tx = 0.5; for (let i = 0; i < 60 && !tb.events.some((e) => e[0] === 'goal'); i++) tb.step(1 / 60); R.goal = [tb.score.join('-'), tb.events.filter((e) => e[0] === 'goal').length]; }
{ const tb = new Table(); tb.pause = 0; tb.puck = { x: 0.4, z: -0.3, vx: 3, vz: 0 }; tb.m.forEach((m) => { m.x = m.tx = -0.5; }); for (let i = 0; i < 20; i++) tb.step(1 / 60); R.rail = [+tb.puck.vx.toFixed(2), tb.puck.x < T.W]; }
{ const tb = new Table(); tb.pause = 0; tb.puck = { x: 0, z: 0.6, vx: 0, vz: 0 }; tb.m[0].x = 0; tb.m[0].z = 0.9; tb.m[0].tx = 0; tb.m[0].tz = 0.9; tb.aim(0, 0, 0.2); let first = null; for (let i = 0; i < 30 && !first; i++) { tb.step(1 / 60); const h = tb.events.find((e) => e[0] === 'hit'); if (h) first = [+tb.puck.vz.toFixed(2), +h[2].toFixed(2)]; } R.strike = first; }
{ const tb = new Table(); tb.aim(0, 0, -0.8); tb.aim(1, 0, 0.8); for (let i = 0; i < 60; i++) tb.step(1 / 60); R.halves = [tb.m[0].z > 0, tb.m[1].z < 0]; }
{ const c = crossX({ x: 0, z: 0, vx: 1, vz: -1 }, -1.0), c2 = crossX({ x: 0, z: 0, vx: 0.2, vz: -2 }, -1); R.cross = [+c.x.toFixed(3), +c2.x.toFixed(3), crossX({ x: 0, z: 0, vx: 1, vz: 1 }, -1)]; }
{ const tb = new Table({ to: 2 }); for (let g = 0; g < 2; g++) { tb.pause = 0; tb.puck = { x: 0, z: -1.0, vx: 0, vz: -4 }; tb.m[1].x = tb.m[1].tx = 0.5; for (let i = 0; i < 60; i++) tb.step(1 / 60); } R.match = [tb.over, tb.winner, tb.score.join('-')]; }
R.rails = rails().length;
console.log(JSON.stringify(out));
