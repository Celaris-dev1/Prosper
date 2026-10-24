// Penalty: whole shootouts between bot kickers and bot keepers of different skill through the real ball flight, plus
// the frame (post, bar), wide and over misses, keeper reach and timing, and the shootout's early-finish rules.
import { PITCH, KEEPER, Kick, Keeper, strike, botKeep, botAim, Shootout, mulberry } from '../../conductor/skill_seeds/threejs__penalty_3d__small/units/penalty/Penalty.js';

const out = { kicks: {}, shootouts: [], rules: {} };
// conversion rate by kicker/keeper skill
for (const [name, ks, gs] of [['even', 0.7, 0.7], ['strong_kicker', 1, 0.4], ['strong_keeper', 0.4, 1]]) {
  const r = mulberry(7 + name.length), tally = { goal: 0, saved: 0, miss: 0, post: 0 };
  for (let i = 0; i < 400; i++) {
    const aim = botAim({ skill: ks, r }), st = strike(aim, r, ks), k = new Keeper(); botKeep(k, st, { skill: gs, r });
    const kk = new Kick(st).run(k); tally[kk.result]++; if (kk.events.some((e) => e[0] === 'post' || e[0] === 'bar')) tally.post++;
  }
  out.kicks[name] = tally;
}
for (let s = 0; s < 40; s++) {
  const r = mulberry(100 + s), so = new Shootout();
  while (so.winner === null && so.kicks[0].length < 30) { const aim = botAim({ skill: 0.7, r }), st = strike(aim, r, 0.7), k = new Keeper(); botKeep(k, st, { skill: 0.7, r }); so.add(new Kick(st).run(k).result === 'goal'); }
  out.shootouts.push({ winner: so.winner, n: so.kicks[0].length + so.kicks[1].length, goals: so.goals, sd: so.suddenDeath });
}
const R = out.rules, still = () => new Keeper(), none = null;
const ex = (aim) => ({ ...aim, ax: aim.x, ay: aim.y, speed: 16 + (aim.power ?? 0.7) * 15, curl: aim.curl ?? 0 });
R.corner = new Kick(ex({ x: 3.0, y: 0.4 })).run(still()).result;            // keeper stays in the middle
R.centre = new Kick(ex({ x: 0.2, y: 1.0 })).run(still()).result;            // straight at the keeper
R.wide = new Kick(ex({ x: 4.6, y: 0.5 })).run(none).result;
R.over = new Kick(ex({ x: 0, y: 3.4 })).run(none).result;
{ const k = new Kick(ex({ x: PITCH.goalW / 2, y: 1.0 })).run(none); R.post = k.events.some((e) => e[0] === 'post'); }
{ const k = new Kick(ex({ x: 1.0, y: PITCH.goalH + 0.02 })).run(none); R.bar = k.events.some((e) => e[0] === 'bar'); }
{ const k = new Keeper(); k.dive(2.8, 0.5, 0); R.diveSave = new Kick(ex({ x: 2.9, y: 0.4 })).run(k).result; }
{ const k = new Keeper(); k.dive(2.8, 0.5, 0.6); R.lateDive = new Kick(ex({ x: 2.9, y: 0.4, power: 0.9 })).run(k).result; }
{ const k = new Keeper(); k.dive(-2.8, 0.5, 0); R.wrongWay = new Kick(ex({ x: 2.9, y: 0.4 })).run(k).result; }
{ const k = new Keeper(); k.dive(2.8, 2.2, 0); R.topCornerReach = new Kick(ex({ x: 3.4, y: 2.2, power: 0.95 })).run(k).result; }
{ const a = new Kick(ex({ x: 1.0, y: 1.0, curl: 0.6 })), b = new Kick(ex({ x: 1.0, y: 1.0 })); a.run(null); b.run(null); R.curlLands = [a.arrive.x, b.arrive.x].map((v) => +v.toFixed(2)); }
{ const r = mulberry(3); const sp = (p) => { let s = 0; for (let i = 0; i < 300; i++) { const st = strike({ x: 0, y: 1, power: p }, r); s += Math.abs(st.ax); } return s / 300; }; R.scatter = [sp(0.5), sp(0.8), sp(1)].map((v) => +v.toFixed(3)); }
{ const s = new Shootout(); for (const g of [1, 0, 1, 0, 1, 0]) s.add(g); R.earlyWin = [s.winner, s.kicks[0].length + s.kicks[1].length]; }
{ const s = new Shootout(); for (let i = 0; i < 10; i++) s.add(true); const sd = s.suddenDeath && s.winner === null; s.add(true); s.add(false); R.sudden = [sd, s.winner]; }
{ const s = new Shootout(); for (const g of [1, 1, 1, 1, 1, 1, 1, 1, 0, 1]) s.add(g); R.fiveEach = s.winner; }
console.log(JSON.stringify(out));
