// Ski: bot runs on every discipline and seed through the real skier physics, plus tuck, brake, skid, missed-gate,
// tree-crash and kicker rules.
import { SKI, DISCIPLINES, Course, Skier, botSki } from '../../conductor/skill_seeds/threejs__ski_3d__small/units/ski/Ski.js';

const DT = 1 / 60, out = { runs: [], rules: {} };
const run = (s, ctl, max = 400) => { while (!s.done && s.t < max) { ctl(s); s.step(DT); } return s; };
for (const kind of Object.keys(DISCIPLINES)) for (let seed = 1; seed <= 4; seed++) for (const skill of [1, 0.5]) {
  const s = run(new Skier(new Course(kind, seed)), (k) => botSki(k, { skill }));
  out.runs.push({ kind, seed, skill, done: s.done, time: +s.time.toFixed(2), missed: s.missed, crashes: s.crashes, jumps: s.events.filter((e) => e[0] === 'jump').length, maxV: 0 });
}
const R = out.rules, c = new Course('giant', 2);
{ const s = run(new Skier(c), (k) => { k.input.steer = 0; }, 300); R.straight = { done: s.done, missed: s.missed, passed: s.passed, crashes: s.crashes }; }
const speedAfter = (inp, secs = 6) => { const s = new Skier(new Course('downhill', 3)); for (let i = 0; i < secs / DT; i++) { Object.assign(s.input, inp); s.step(DT); } return +s.v.toFixed(2); };
R.tuck = speedAfter({ tuck: true }); R.normal = speedAfter({}); R.brake = speedAfter({ brake: true });
{ const s = new Skier(new Course('downhill', 3)); for (let i = 0; i < 5 / DT; i++) { s.input.tuck = true; s.step(DT); } const v0 = s.v; let sk = 0; for (let i = 0; i < 1 / DT; i++) { s.input.tuck = false; s.input.steer = i % 40 < 20 ? 1 : -1; s.step(DT); sk = Math.max(sk, s.skidding); } R.skid = { v0: +v0.toFixed(1), v1: +s.v.toFixed(1), skidding: sk > 0 }; }
{ const cc = new Course('giant', 5), s = new Skier(cc); const tr = cc.trees.find((t) => t.d > 40); s.x = tr.x; s.d = tr.d - 3; s.v = 10; s.th = 0; cc.D.piste = 999; for (let i = 0; i < 60; i++) s.step(DT); R.tree = s.crashes > 0 && s.pen >= SKI.crashPen; }
{ const cc = new Course('downhill', 1), q = cc.kickers[0], s = new Skier(cc); s.x = q.x; s.d = q.d - 15; s.v = 22; s.y = cc.height(s.x, s.d); let air = 0, maxH = 0; for (let i = 0; i < 4 / DT; i++) { s.input.steer = 0; s.step(DT); if (s.air) { air += DT; maxH = Math.max(maxH, s.y - cc.height(s.x, s.d)); } } R.kicker = { air: +air.toFixed(2), maxH: +maxH.toFixed(2), crashes: s.crashes }; }
{ const cc = new Course('downhill', 1), q = cc.kickers[0], s = new Skier(cc); s.x = q.x; s.d = q.d - 15; s.v = 22; s.y = cc.height(s.x, s.d); for (let i = 0; i < 4 / DT; i++) { if (s.air) s.th = 1.0; s.step(DT); } R.sideLanding = s.events.some((e) => e[0] === 'crash' && e[1] === 'landing'); }
console.log(JSON.stringify(out));
