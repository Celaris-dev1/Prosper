// Basketball: whole three-point contests by bot shooters of different skill through the real ball flight, plus the
// ideal shot from every rack, rim and board bounces, timing and power errors, and the money-ball scoring.
import { COURT, RACKS, Shot, solve, release, Contest, botRelease, mulberry } from '../../conductor/skill_seeds/threejs__basketball_3d__small/units/hoops/Hoops.js';

const out = { contests: [], rules: {} };
for (const [name, skill] of [['pro', 1], ['good', 0.7], ['rookie', 0.3]]) for (let k = 0; k < 6; k++) {
  const r = mulberry(40 + k), c = new Contest({ time: 999 }); let swish = 0, rim = 0, board = 0;
  while (!c.over) { const s = botRelease(c.spot, { skill, r }).run(); c.shot(s.made, s.swish); if (s.made && s.swish) swish++; if (s.rimHits) rim++; if (s.board) board++; }
  out.contests.push({ bot: name, score: c.score, made: c.made, swish, rim, board });
}
const R = out.rules;
R.ideal = RACKS.map((rk) => { const s = release(rk, {}).run(); return s.made ? (s.swish ? 'swish' : 'in') : 'miss'; });
R.short = release(RACKS[2], { power: 0.85 }).run().made; R.long = release(RACKS[2], { power: 1.15 }).run().made;
R.early = release(RACKS[2], { timing: -0.25 }).run().made; R.late = release(RACKS[2], { timing: 0.25 }).run().made;
R.wide = release(RACKS[2], { aim: 0.06 }).run().made;
{ const s = new Shot({ x: 0.0, y: 3.6, z: COURT.hoopZ + COURT.rimR, vx: 0, vy: -1, vz: 0 }).run(); R.rimBounce = s.rimHits > 0; }
{ const s = new Shot({ x: 0.3, y: 3.3, z: -0.2, vx: 0, vy: 0.5, vz: -5 }).run(); R.boardBounce = s.board && s.p.z > COURT.boardZ; }
{ const s = new Shot({ x: 0, y: 3.5, z: COURT.hoopZ, vx: 0, vy: -0.5, vz: 0 }).run(); R.dropIn = s.made && s.swish; }
{ const c = new Contest(); for (let i = 0; i < 25; i++) c.shot(true); R.perfect = c.score; const c2 = new Contest({ time: 10 }); c2.tick(11); R.clock = c2.over && c2.shot(true) === 0; }
R.solveSpeeds = RACKS.map((rk) => +solve({ x: rk.x, y: 2.2, z: rk.z }).speed.toFixed(2));
console.log(JSON.stringify(out));
