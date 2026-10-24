// Rail shooter: whole stages flown by bot pilots of different skill through the stage script, enemies, lasers,
// missiles, rolls and the boss, plus checks of the individual rules (laser kill, lock-on, deflect, ring, ram damage,
// boss core shielded until its turrets fall).
import { R as RR, Run, makeStage, botPilot, mulberry, KINDS } from '../../conductor/skill_seeds/threejs__railshooter_3d__small/units/rail/Rail.js';

const out = { runs: [], rules: {} };
for (const [name, skill] of [['ace', 0.95], ['pilot', 0.7], ['rookie', 0.35], ['idle', -1]]) for (let k = 0; k < 4; k++) {
  const run = new Run({ seed: 3 + k * 11 }), r = mulberry(50 + k), st = {}; let t = 0;
  while (!run.over && t < 400) { const inp = skill >= 0 ? botPilot(run, { skill, r, state: st }) : {}; run.step(1 / 60, inp); t += 1 / 60; run.events.length = 0; }
  out.runs.push({ bot: name, won: run.won, over: run.over, t: +t.toFixed(1), score: run.score, shield: Math.round(run.p.shield), progress: +run.progress().toFixed(2), ...run.stats, acc: +(run.stats.hits / Math.max(1, run.stats.fired)).toFixed(2) });
}
const Q = out.rules;
{ const s = makeStage({ seed: 1 }); const kinds = {}; for (const e of s.ev) kinds[e.kind] = (kinds[e.kind] || 0) + 1; Q.stage = { n: s.ev.length, kinds, sorted: s.ev.every((e, i) => !i || s.ev[i - 1].d <= e.d), bossAt: s.bossAt }; }
{ const run = new Run({ seed: 1 }); run.stage.ev = []; const e = run._spawn({ kind: 'fighter', x: 0, y: 0, pat: 'sway', life: 30 }); e.base = [run.p.x, run.p.y]; for (let i = 0; i < 240 && e.alive; i++) run.step(1 / 60, { fire: true }); Q.laserKill = [!e.alive, run.stats.kills, run.stats.fired > 0]; }
{ const run = new Run({ seed: 1 }); run.stage.ev = []; const es = [-2, 0, 2].map((x) => { const e = run._spawn({ kind: 'fighter', x, y: 0, pat: 'drift', life: 30 }); e.base = [x, 0]; return e; }); for (let i = 0; i < 150; i++) run.step(1 / 60, { lock: true }); const locked = run.p.lock.length; for (let i = 0; i < 180; i++) run.step(1 / 60, {}); Q.lock = [locked, run.stats.missileKills, run.p.missileCd > 0]; }
{ const run = new Run({ seed: 1 }); run.stage.ev = []; run.bullets.push({ x: 0, y: 0, z: -6, vx: 0, vy: 0, vz: 30, life: 5 }); run.step(1 / 60, { roll: 1 }); for (let i = 0; i < 40; i++) run.step(1 / 60, {}); const rolled = [run.stats.deflects, run.p.shield];
  const run2 = new Run({ seed: 1 }); run2.stage.ev = []; run2.bullets.push({ x: 0, y: 0, z: -6, vx: 0, vy: 0, vz: 30, life: 5 }); for (let i = 0; i < 40; i++) run2.step(1 / 60, {}); Q.deflect = [rolled, run2.p.shield]; }
{ const run = new Run({ seed: 1, shield: 100 }); run.stage.ev = []; run.p.shield = 50; const g = run._spawn({ kind: 'ring', x: 0, y: 0 }); for (let i = 0; i < 600 && g.alive; i++) run.step(1 / 60, {}); Q.ring = [run.stats.rings, run.p.shield]; }
{ const run = new Run({ seed: 1 }); run.stage.ev = []; run._spawn({ kind: 'rock', x: 0, y: 0, size: 1 }); for (let i = 0; i < 600; i++) run.step(1 / 60, {}); Q.ram = [run.p.shield, run.stats.damage]; }
{ const run = new Run({ seed: 1, bossHp: 0.25 }); run.stage.ev = []; run.d = run.stage.bossAt; run.step(1 / 60, {}); const B = run.boss; for (let i = 0; i < 120; i++) { run.p.x = B.core.x; run.p.y = B.core.y; run.p.shield = 100; run.step(1 / 60, { fire: true }); } const shielded = B.core.shielded && B.core.hp === KINDS.bossCore.hp * 0.25;
  for (const t of B.turrets) t.hp = 0, t.alive = false; for (let i = 0; i < 1200 && !run.over; i++) { run.p.x = B.core.x; run.p.y = B.core.y; run.p.shield = 100; run.step(1 / 60, { fire: true }); } Q.boss = [shielded, run.won, run.stats.bossDead]; }
console.log(JSON.stringify(out));
