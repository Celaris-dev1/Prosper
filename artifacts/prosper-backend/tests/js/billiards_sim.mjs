// Pool: whole eight-ball games between bots of different skill through the real physics and referee; rules checks
// for scratches, early eights, wrong-ball fouls and group assignment; and the break spreads the rack.
import { TABLE, rack, Shot, Match, botShot, pockets } from '../../conductor/skill_seeds/threejs__billiards_3d__small/units/pool/Pool.js';

function mulberry(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }
const run = (s) => { while (!s.done) s.step(1 / 30); return s; };
const out = { games: [], rules: {} };
const skills = { pro: 0.004, rookie: 0.05 };
for (let g = 0; g < 12; g++) {
  const rng = mulberry(1000 + g), m = new Match(TABLE, rng), who = g % 2 ? ['rookie', 'pro'] : ['pro', 'rookie'];
  let shots = 0, fouls = 0, maxRun = 0, runLen = 0;
  while (m.winner === null && shots < 200) {
    const th = botShot(m, { err: skills[who[m.turn]], r: rng }), s = run(new Shot(m.balls, th)), before = m.turn, res = m.apply(s);
    shots++; if (res.foul) fouls++; if (res.keep && m.turn === before) { runLen++; maxRun = Math.max(maxRun, runLen); } else runLen = 0;
  }
  out.games.push({ winner: m.winner === null ? null : who[m.winner], shots, fouls, maxRun, groups: m.groups });
}
{ const m = new Match(TABLE, mulberry(5)), b = run(new Shot(m.balls, { angle: 0, speed: 8.5 })); const moved = b.balls.filter((x) => x.n && Math.hypot(x.x - m.balls.find((y) => y.n === x.n).x, x.z - m.balls.find((y) => y.n === x.n).z) > 0.1).length; out.rules.breakSpreads = moved >= 8; }
{ // scratch: cue ball straight into a corner pocket with nothing in the way
  const m = new Match(TABLE, mulberry(6)); m.broken = true; m.balls = [{ n: 0, x: 0.9, z: 0.3, vx: 0, vz: 0, in: false }, { n: 3, x: -0.5, z: 0, vx: 0, vz: 0, in: false }, { n: 11, x: -0.6, z: 0.2, vx: 0, vz: 0, in: false }, { n: 8, x: -0.9, z: -0.3, vx: 0, vz: 0, in: false }];
  const pk = pockets()[5], s = run(new Shot(m.balls, { angle: Math.atan2(pk.z - 0.3, pk.x - 0.9), speed: 2 })), r = m.apply(s);
  out.rules.scratch = r.foul && r.reason === 'no ball hit' || r.reason === 'scratch'; out.rules.ballInHand = m.ballInHand && m.turn === 1;
}
{ // early 8: potting the 8 while you still have balls loses
  const m = new Match(TABLE, mulberry(7)); m.broken = true; m.groups = ['solids', 'stripes'];
  m.balls = [{ n: 0, x: -0.6, z: 0, vx: 0, vz: 0, in: false }, { n: 8, x: 1.0, z: 0.45, vx: 0, vz: 0, in: false }, { n: 2, x: -1.0, z: -0.4, vx: 0, vz: 0, in: false }, { n: 12, x: 0, z: -0.4, vx: 0, vz: 0, in: false }];
  const pk = pockets()[5], dx = pk.x - 1.0, dz = pk.z - 0.45, d = Math.hypot(dx, dz), gx = 1.0 - dx / d * TABLE.r * 2, gz = 0.45 - dz / d * TABLE.r * 2;
  const s = run(new Shot(m.balls, { angle: Math.atan2(gz, gx + 0.6), speed: 3 })), r = m.apply(s); out.rules.early8 = s.potted.includes(8) && r.winner === 1;
}
{ // wrong ball first is a foul; groups are taken from the first legal pot
  const m = new Match(TABLE, mulberry(8)); m.broken = true; m.groups = ['solids', 'stripes'];
  m.balls = [{ n: 0, x: -0.6, z: 0, vx: 0, vz: 0, in: false }, { n: 12, x: 0, z: 0, vx: 0, vz: 0, in: false }, { n: 2, x: 0.8, z: 0.4, vx: 0, vz: 0, in: false }];
  const r = m.apply(run(new Shot(m.balls, { angle: 0, speed: 1.5 }))); out.rules.wrongFirst = r.foul && m.turn === 1;
  const m2 = new Match(TABLE, mulberry(9)); m2.broken = true;
  m2.balls = [{ n: 0, x: 0.6, z: 0.2, vx: 0, vz: 0, in: false }, { n: 13, x: 1.0, z: 0.45, vx: 0, vz: 0, in: false }, { n: 4, x: -0.5, z: -0.3, vx: 0, vz: 0, in: false }];
  const pk = pockets()[5], dx = pk.x - 1.0, dz = pk.z - 0.45, d = Math.hypot(dx, dz), gx = 1.0 - dx / d * TABLE.r * 2, gz = 0.45 - dz / d * TABLE.r * 2;
  const s2 = run(new Shot(m2.balls, { angle: Math.atan2(gz - 0.2, gx - 0.6), speed: 2.5 })), r2 = m2.apply(s2); out.rules.groupsFromPot = s2.potted.includes(13) ? m2.groups[0] === 'stripes' && r2.keep : 'nopot';
}
console.log(JSON.stringify(out));
