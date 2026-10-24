// Naval: islands are spaced, broadsides land, an autopilot wins whole battles, a ship that does nothing sinks.
import { Battle, playerBot, makeIslands, Ship, SEA } from '../../conductor/skill_seeds/threejs__naval_3d__small/units/sea/Sim.js';

function battle(seed, { bot = true, waves = 4, difficulty = 'normal', cap = 900 } = {}) {
  const b = new Battle({ seed, waves, difficulty }); const dt = 1 / 30; const ev = {};
  while (!b.over && b.t < cap) { if (bot) playerBot(b, dt); b.step(dt); for (const e of b.events.splice(0)) { const k = e[0] === 'hit' ? (e[1] === b.player.id ? 'hitMe' : 'hitFoe') : e[0] === 'fire' ? (e[1] === b.player.id ? 'fireMe' : 'fireFoe') : e[0]; ev[k] = (ev[k] || 0) + 1; } }
  return { seed, over: b.over, t: Math.round(b.t), wave: b.wave, kills: b.kills, hp: Math.round(b.player.hp), gold: b.player.gold, ev };
}
const out = { islands: [], bot: [], idle: [], hard: [] };
for (let s = 1; s <= 10; s++) {
  const I = makeIslands(s); let minGap = 1e9, nearStart = 0;
  for (const a of I) { if (Math.hypot(a.x, a.z) < a.r + 30) nearStart++; for (const b of I) if (a !== b) minGap = Math.min(minGap, Math.hypot(a.x - b.x, a.z - b.z) - a.r - b.r); }
  out.islands.push({ n: I.length, minGap: Math.round(minGap), nearStart, forts: I.filter((i) => i.fort).length });
}
for (let s = 1; s <= 8; s++) out.bot.push(battle(s));
for (let s = 1; s <= 3; s++) out.idle.push(battle(s, { bot: false }));
for (let s = 1; s <= 3; s++) out.hard.push(battle(s, { difficulty: 'hard' }));
// a broadside fired at a ship abeam hits it
{ const b = new Battle({ seed: 3, waves: 1 }); const p = b.player; const e = b.add(new Ship(0, 'brig', 'enemy', -26, 0, 0)); e.sail = 0; e.speed = 0;
  b.fire(p, 1); let hits = 0; for (let i = 0; i < 120; i++) { b.balls.forEach(() => {}); b.step(1 / 60); hits += b.events.filter((x) => x[0] === 'hit' && x[1] === e.id).length; b.events.length = 0; if (b.ships.length > 2) break; }
  out.starboardHits = hits; }
console.log(JSON.stringify(out));
