// Pinball: whole three-ball games by bots of different skill through the table physics and rules, plus the flipper
// shot, bumper and sling kicks, drop-target bank reset, lane multiplier, skill shot, ball save and containment.
import { T, layout, Table, botControl, mulberry } from '../../conductor/skill_seeds/threejs__pinball_3d__small/units/pinball/Pinball.js';

const out = { games: [], rules: {} };
const inside = (b) => b.x > 0.29 - 0.05 && b.x < 9.71 + 0.05 && b.y < 20.0 && b.y > -1;
for (const [name, skill] of [['good', 0.95], ['ok', 0.6], ['none', -1]]) for (let k = 0; k < 6; k++) {
  const r = mulberry(70 + k * 13 + name.length), tb = new Table({ seed: 5 + k }), st = {}; let t = 0, escaped = 0;
  while (!tb.over && t < 900) { if (skill >= 0) botControl(tb, { skill, r, state: st }); else if (tb.inLane && tb.ball && tb.ball.x > 9.05) tb.launch(0.8); tb.step(1 / 120); t += 1 / 120; if (tb.ball && !inside(tb.ball)) escaped++; }
  out.games.push({ bot: name, score: tb.score, t: +t.toFixed(1), over: tb.over, escaped, ...tb.stats });
}
const R = out.rules;
{ // a ball resting on the raised left flipper's path gets fired up the table
  const tb = new Table(); tb.inLane = false; tb.ball = { x: 3.9, y: 2.2, vx: 0, vy: -2 }; for (let i = 0; i < 12; i++) tb.step(1 / 120); tb.setFlip(0, true); let maxY = 0; for (let i = 0; i < 240; i++) { tb.step(1 / 120); maxY = Math.max(maxY, tb.ball ? tb.ball.y : 0); } R.flipperShot = +maxY.toFixed(1);
}
{ const tb = new Table(); tb.inLane = false; tb.ball = { x: 4.85, y: 9.5, vx: 0, vy: 8 }; for (let i = 0; i < 60; i++) tb.step(1 / 120); R.bumper = tb.events.some((e) => e[0] === 'bumper'); }
{ const tb = new Table(); tb.inLane = false; tb.ball = { x: 2.7, y: 6.0, vx: -4, vy: -6 }; for (let i = 0; i < 60; i++) tb.step(1 / 120); R.sling = tb.events.some((e) => e[0] === 'sling'); }
{ const tb = new Table(); tb.inLane = false; for (let i = 0; i < 3; i++) { tb.ball = { x: 2.0, y: 8.4 + i * 0.85, vx: -14, vy: 0 }; for (let k = 0; k < 40; k++) tb.step(1 / 120); } const bank = tb.events.some((e) => e[0] === 'bank'); for (let k = 0; k < 200; k++) { tb.ball = { x: 5, y: 12, vx: 0, vy: 0 }; tb.step(1 / 120); } R.dropBank = [bank, tb.drops.every(Boolean)]; }
{ const tb = new Table(); tb.inLane = false; for (const x of [3.4, 4.7, 6.0]) { tb.ball = { x, y: 16.6, vx: 0, vy: -3 }; for (let k = 0; k < 20; k++) tb.step(1 / 120); } R.mult = tb.mult; }
{ const tb = new Table(); const lane = tb.skillLane; tb.launch(1); tb.ball = { x: [3.4, 4.7, 6.0][lane], y: 16.6, vx: 0, vy: -3 }; for (let k = 0; k < 20; k++) tb.step(1 / 120); R.skill = tb.events.some((e) => e[0] === 'skill'); }
{ const tb = new Table(); tb.launch(0.5); tb.ball = { x: 4.65, y: 1.0, vx: 0, vy: -10 }; for (let k = 0; k < 60; k++) tb.step(1 / 120); R.save = [tb.stats.saves, tb.ballNo, tb.inLane]; }
{ const tb = new Table(); tb.launch(1); let top = 0; for (let k = 0; k < 120; k++) { tb.step(1 / 120); top = Math.max(top, tb.ball.y); } R.launchTop = +top.toFixed(1); R.leftLane = tb.ball.x < 9.0 || tb.inLane === false; }
{ const L = layout(); R.flipGap = +((L.flippers[1].px - Math.cos(L.flippers[1].rest) * L.flippers[1].len) - (L.flippers[0].px + Math.cos(L.flippers[0].rest) * L.flippers[0].len)).toFixed(2); }
console.log(JSON.stringify(out));
