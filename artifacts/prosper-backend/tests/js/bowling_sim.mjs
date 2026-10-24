// Bowling: scoring rules on known games, then whole games bowled through the real physics by a precise bot, a sloppy
// bot and a straight-down-the-middle thrower; plus a gutter ball and a pocket hit.
import { LANE, rack, scoreFrames, nextBall, freshRack, Roll, botThrow, trace, aimFor, mulberry } from '../../conductor/skill_seeds/threejs__bowling_3d__small/units/lane/Bowling.js';

const out = { scoring: {}, games: {}, rules: {} };
const last = (r) => scoreFrames(r)[9];
out.scoring = { perfect: last(Array(12).fill(10)), spares: last(Array(21).fill(5)), gutter: last(Array(20).fill(0)), nines: last(Array(10).fill([9, 0]).flat()),
  mixed: last([10, 7, 3, 9, 0, 10, 0, 8, 8, 2, 0, 6, 10, 10, 10, 8, 1]),
  overPerfect: nextBall(Array(12).fill(10)).over, overOpen: nextBall(Array(20).fill(1)).over, notOver: nextBall(Array(19).fill(1)).over,
  tenthSpare: nextBall([...Array(18).fill(0), 5, 5]).over, freshAfterTenthStrike: freshRack([...Array(18).fill(0), 10]), notFreshMid: freshRack([3]) };

function game(policy, seed) {
  const rng = mulberry(seed), rolls = []; let pins = rack(), strikes = 0, guards = 0;
  while (!nextBall(rolls).over && guards++ < 30) {
    if (freshRack(rolls)) pins = rack();
    const th = policy(pins, rng), r = new Roll(pins, th, LANE, rng);
    while (!r.done) r.step(1 / 60);
    const n = r.knocked; rolls.push(n); if (n === 10 && r.start === 10) strikes++;
    const fallen = new Set(r.pins.filter((p) => p.down || p.gone).map((p) => p.n));
    pins = pins.filter((p) => !fallen.has(p.n)).map((p) => ({ ...p, ...r.pins.find((q) => q.n === p.n) }));
  }
  return { score: last(rolls), strikes, balls: rolls.length };
}
const avg = (a) => a.reduce((s, g) => s + g.score, 0) / a.length;
for (const [name, pol] of Object.entries({
  pro: (p, r) => botThrow(p, { err: 0.012, r }),
  sloppy: (p, r) => botThrow(p, { err: 0.16, r }),
  straight: () => ({ x: 0, angle: 0, speed: 8, spin: 0 }),
})) { const gs = []; for (let s = 1; s <= 12; s++) gs.push(game(pol, s * 7919)); out.games[name] = { avg: avg(gs), min: Math.min(...gs.map((g) => g.score)), max: Math.max(...gs.map((g) => g.score)), strikes: gs.reduce((s, g) => s + g.strikes, 0) / gs.length }; }

{ const r = new Roll(rack(), { x: 0, angle: 0.06, speed: 8, spin: 0 }); while (!r.done) r.step(1 / 60); out.rules.gutter = { knocked: r.knocked, gutter: r.ball.gutter }; }
{ const a = aimFor(0.06, { x: 0.2, speed: 8.2, spin: 0.55 }), t = trace(0.2, a, 8.2, 0.55); out.rules.aim = { err: Math.abs(t.x - 0.06), hooks: a < 0 }; }
console.log(JSON.stringify(out));
