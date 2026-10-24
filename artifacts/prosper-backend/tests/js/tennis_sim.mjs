// Tennis: bot-vs-bot matches through the ball physics, shot solver, rules and scoring, plus checks of the scoring
// (deuce, advantage, tiebreak, serve order), the solver landing on target over the net, net and out calls, faults.
import { COURT, Ball, Match, Rally, solve, netHeight, inBox, inCourt, bot, mulberry } from '../../conductor/skill_seeds/threejs__tennis_3d__small/units/tennis/Tennis.js';

const out = { matches: [], rules: {} };
function play(sk0, sk1, seed, { games = 4, sets = 1 } = {}) {
  const R = new Rally({ games, sets, seed, server: seed % 2, surface: ['hard', 'grass', 'clay'][seed % 3] }), st = [{}, {}]; let t = 0, stuck = 0;
  while (R.state !== 'over' && t < 3600) {
    bot(R, 0, { skill: sk0, state: st[0], dt: 1 / 60 }); bot(R, 1, { skill: sk1, state: st[1], dt: 1 / 60 });
    R.step(1 / 60); t += 1 / 60;
    if (R.state === 'dead') { if (R.deadT > 0.8) R.next(); }
    if (R.state === 'rally' && R.hitT > 8) { stuck++; R._end(1 - R.lastHitter, 'out'); }
    R.events.length = 0;
  }
  return { winner: R.m.winner, sets: R.m.setScores, t: +t.toFixed(0), stuck, ...R.stats, shotsPerRally: +(R.stats.shots / Math.max(1, R.stats.rallies)).toFixed(2) };
}
for (const [a, b, n] of [[0.9, 0.9, 4], [0.9, 0.4, 4], [0.4, 0.9, 4], [0.6, 0.6, 3]]) for (let k = 0; k < n; k++) out.matches.push({ a, b, ...play(a, b, 11 + k * 7 + Math.round(a * 10)) });
const R = out.rules;
{ const m = new Match({ games: 6, server: 0 }); for (let i = 0; i < 3; i++) { m.point(0); m.point(1); } const deuce = m.callText(); m.point(0); const adv = m.callText(); m.point(1); const back = m.callText(); m.point(1); m.point(1); R.deuce = [deuce, adv, back, m.games.join('-'), m.server]; }
{ const m = new Match({ games: 6, server: 0 }); const call = []; m.point(0); call.push(m.callText()); m.point(1); call.push(m.callText()); m.point(0); call.push(m.callText()); R.calls = call; }
{ const m = new Match({ games: 2, sets: 1, server: 0 }); const win = (i) => { for (let k = 0; k < 4; k++) m.point(i); }; win(0); win(1); win(0); win(1); const tb = m.tb, srv = m.server; const order = []; for (let k = 0; k < 5; k++) { order.push(m.server); m.point(k % 2); } for (let k = 0; k < 7; k++) m.point(0); R.tiebreak = [tb, srv, order, m.winner, m.setScores]; }
{ // the solver lands on target and clears the net
  let worst = 0, cleared = true; const r = mulberry(3);
  for (let k = 0; k < 200; k++) {
    const p = [(r() - 0.5) * 8, 0.5 + r() * 1.5, COURT.L - r() * 4], tx = (r() - 0.5) * 7, tz = -(2 + r() * 9), spin = [1, 0.3, -0.4][k % 3];
    const b = new Ball(); b.set(p, solve(p, tx, tz, 15 + r() * 15, spin, 0.2), spin); const ev = []; let land = null;
    for (let i = 0; i < 2400 && !land; i++) { b.step(1 / 240, ev); for (const e of ev) { if (e[0] === 'net' || e[0] === 'cord') cleared = false; if (e[0] === 'bounce' && !land) land = [e[1], e[2]]; } ev.length = 0; }
    worst = Math.max(worst, Math.hypot(land[0] - tx, land[1] - tz));
  }
  R.solver = [+worst.toFixed(3), cleared];
}
{ const b = new Ball(); b.set([0, 0.5, 5], [0, 0.5, -20]); const ev = []; for (let i = 0; i < 240; i++) b.step(1 / 240, ev); R.netStop = ev.some((e) => e[0] === 'net') && b.p[2] > 0; }
R.netHeights = [netHeight(0), +netHeight(COURT.W + 0.914).toFixed(3)];
R.box = [inBox(-2, -3, 1, 0.9), inBox(2, -3, 1, 0.9), inBox(-2, -7, 1, 0.9), inBox(2, 3, -1, -0.9), inCourt(4.1, -11.8), inCourt(4.3, 0)];
{ // a serve into the wrong box is a fault, two make a double fault
  const Rr = new Rally({ seed: 2, server: 0 }); const faults = [];
  for (let k = 0; k < 2; k++) { Rr.toss(); for (let i = 0; i < 40; i++) Rr.step(1 / 60); Rr.ball.p[1] = 2.8; Rr.state = 'toss'; const p = [...Rr.ball.p]; Rr.serve({ q: 1 }); Rr.ball.set(p, solve(p, 3, -3, 30, 0, 0.1)); for (let i = 0; i < 120 && Rr.state === 'rally'; i++) Rr.step(1 / 60); faults.push(Rr.events.filter((e) => e[0] === 'fault').length); Rr.next(); }
  R.doubleFault = [faults, Rr.m.points.join('-'), Rr.stats.doubles[0]];
}
{ // a clean winner: rival never moves
  const Rr = new Rally({ seed: 4, server: 0 }); Rr.toss(); for (let i = 0; i < 38; i++) Rr.step(1 / 60); Rr.serve({ aim: 1, q: 1, power: 0.6 }); for (let i = 0; i < 300 && Rr.state === 'rally'; i++) Rr.step(1 / 60); R.ace = Rr.events.filter((e) => e[0] === 'point').map((e) => [e[1], e[2]]);
}
console.log(JSON.stringify(out));
