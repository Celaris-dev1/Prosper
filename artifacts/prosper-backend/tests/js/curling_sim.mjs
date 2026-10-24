// Curling logic checks: draw weight reaches the house, curl size, sweeping, rules, scoring, and bot-vs-bot matches.
import { S, Match, path, speedFor, simulate, scoreEnd, botShot, botSweep, mulberry, dist, inHouse } from '../../conductor/skill_seeds/threejs__curling_3d__small/units/curling/Curling.js';
const mode = process.argv[2] || 'rules';
if (mode === 'rules') {
  const out = {};
  const p0 = path(0, speedFor(S.TEE), 0.0001); const end0 = p0[p0.length - 1]; out.drawStraight = [+end0[0].toFixed(2), +end0[1].toFixed(2)];
  const p1 = path(0, speedFor(S.TEE), 1); const e1 = p1[p1.length - 1]; out.curl = +e1[0].toFixed(2);
  const p2 = path(0, speedFor(S.TEE), 1, true); const e2 = p2[p2.length - 1]; out.swept = [+e2[0].toFixed(2), +e2[1].toFixed(2)];
  // time to stop for a draw
  out.drawTime = +(speedFor(S.TEE) / S.mu).toFixed(1); out.drawSpeed = +speedFor(S.TEE).toFixed(2);
  // a hit removes a stone on the button
  const m = new Match({ seed: 2, hammer: 0 }); m.stones.push({ team: 0, n: -1, x: 0, y: S.TEE, vx: 0, vy: 0, spin: 0, live: true, moving: false });
  const st = simulate(m.stones, 1, 6, 4, 0, 3.0, 0); out.hit = st.map((s) => [s.team, s.live, +s.x.toFixed(2), +s.y.toFixed(2)]);
  // hogged: a short stone is removed
  const m2 = new Match({ seed: 3, hammer: 0 }); m2.throw(0, speedFor(15), 1); for (let i = 0; i < 4000 && m2.state === 'moving'; i++) m2.step(1 / 60); out.hog = [m2.stones[0].live, m2.events.some((e) => e[0] === 'hogged')];
  // free guard zone: knocking out an early guard resets
  const m3 = new Match({ seed: 4, hammer: 0 }); m3.throw(0, speedFor(S.HOG + 3), 0); for (let i = 0; i < 4000 && m3.state === 'moving'; i++) m3.step(1 / 60); const g = m3.stones[0]; out.guard = [g.live, +g.x.toFixed(2), +g.y.toFixed(2)];
  m3.throw(Math.atan2(g.x - 0.08, g.y), 3.4, 1); for (let i = 0; i < 4000 && m3.state === 'moving'; i++) m3.step(1 / 60); out.fgz = [m3.events.some((e) => e[0] === 'fgz'), m3.stones[0].live, +m3.stones[0].y.toFixed(2)];
  // scoring
  const mk = (team, x, y) => ({ team, x, y, live: true }); out.score = [scoreEnd([mk(0, 0, S.TEE + 0.1), mk(0, 0.4, S.TEE), mk(1, 0.9, S.TEE), mk(0, 1.5, S.TEE)]), scoreEnd([mk(1, 0, S.TEE - 2.2)]), scoreEnd([mk(1, 0.2, S.TEE), mk(0, 0.5, S.TEE)])];
  console.log(JSON.stringify(out));
} else {
  const skills = mode === 'skill' ? [0.9, 0.35] : [0.75, 0.75]; const N = +(process.argv[3] || 4), res = [];
  for (let g = 0; g < N; g++) {
    const m = new Match({ ends: 2, stones: 6, seed: 100 + g }), r = mulberry(7 + g); let plan = null, ms = 0; const t0 = Date.now();
    while (!m.over && ms < 2e5) {
      ms++;
      if (m.state === 'aim') { const sh = botShot(m, m.turn, { skill: skills[m.turn], r }); plan = sh.plan; m.throw(sh.angle, sh.speed, sh.spin); }
      else if (m.state === 'moving') m.step(1 / 30, botSweep(m, plan));
      else if (m.state === 'scored') m.nextEnd();
    }
    res.push({ score: m.score, ends: m.endScores, winner: m.winner, stats: m.stats, ms: Date.now() - t0 });
  }
  console.log(JSON.stringify({ res: res.map((x) => [x.score.join('-'), x.ends.map((e) => e.join(':')).join(' '), x.winner, x.ms]), wins0: res.filter((x) => x.winner === 0).length, hits: res.map((x) => x.stats.hits), outs: res.map((x) => x.stats.outs) }));
}
