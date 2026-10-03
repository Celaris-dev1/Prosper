// Headless city sim: validates islands over many seeds and plays whole games with a greedy bot using the real City module.
import { City, BUILDINGS, generate, ORDER } from '../../conductor/skill_seeds/threejs__city_builder__small/units/city_system/City.js';
import { neighbours, distance, fromWorld, toWorld, disc } from '../../conductor/skill_seeds/threejs__city_builder__small/units/hex_system/Hex.js';

function islands() {
  let bad = 0, minForest = 99, minRock = 99, minGrass = 999;
  for (let s = 1; s <= 200; s++) {
    const { cells } = generate(s, 7), all = [...cells.values()], n = (f) => all.filter(f).length;
    const f = n((c) => c.t === 'forest'), r = n((c) => ['hill', 'rock', 'mountain', 'stone'].includes(c.t)), g = n((c) => c.t === 'grass');
    minForest = Math.min(minForest, f); minRock = Math.min(minRock, r); minGrass = Math.min(minGrass, g);
    if (f < 10 || r < 5 || g < 40 || cells.get('0,0').t !== 'grass') bad++;
  }
  const a = JSON.stringify([...generate(5, 7).cells.values()]), b = JSON.stringify([...generate(5, 7).cells.values()]);
  return { bad, minForest, minRock, minGrass, deterministic: a === b, different: a !== JSON.stringify([...generate(6, 7).cells.values()]) };
}

// pick the free cell of the right terrain closest to the hub (optionally scored by a neighbour bonus)
function spot(c, id, score = () => 0) {
  let best = null, bs = -1e9;
  for (const x of c.cells.values()) { if (c.why(id, x.q, x.r) !== null && !(c.why(id, x.q, x.r) === 'not enough resources')) continue; const s = score(x) * 3 - distance(0, 0, x.q, x.r); if (s > bs) { bs = s; best = x; } }
  return best;
}
function count(c, id) { let n = 0; for (const x of c.cells.values()) if (x.b === id) n++; return n; }

function bot(c, { smart = true } = {}) {
  // one decision per day: keep food positive, house the people, then grow the economy
  const r = c.rates();
  const want = [];
  if (c.res.wood < 25 && count(c, 'lumber') < 5) want.push('lumber');
  if (r.food < 1.2 || c.res.food < c.pop * 0.6) want.push('farm');
  if (c.pop + 3 >= c.housing()) want.push('house');
  if (c.res.stone < 14 && count(c, 'mine') < 3) want.push('mine');
  if (count(c, 'farm') >= 3 && count(c, 'mill') < Math.floor(count(c, 'farm') / 2)) want.push('mill');
  if (count(c, 'house') >= 3 && count(c, 'market') < Math.floor(count(c, 'house') / 2)) want.push('market');
  want.push('house', 'farm', 'lumber');
  for (const id of smart ? want : []) {
    if (!c.affordable(id)) continue;
    const sc = id === 'market' ? (x) => c.near(x.q, x.r, 'house') : id === 'mill' ? (x) => c.near(x.q, x.r, 'farm') : id === 'farm' ? (x) => c.near(x.q, x.r, 'mill') : () => 0;
    const s = spot(c, id, sc); if (s && c.build(id, s.q, s.r)) return id;
  }
  return null;
}
function play({ seed = 3, difficulty = 'normal', goal = undefined, days = undefined, smart = true, radius = 7, every = 2 } = {}) {
  const c = new City({ seed, difficulty, goal, days, radius }); let n = 0;
  while (!c.won && !c.lost && n++ < 400) { if (c.day % every === 0) bot(c, { smart }); c.tick(); }
  return { won: c.won, day: c.day, pop: c.pop, built: c.built, score: c.score(), starving: c.starving };
}
function winRate(opts, n = 20) { let w = 0, d = 0; for (let s = 1; s <= n; s++) { const r = play({ ...opts, seed: s }); if (r.won) { w++; d += r.day; } } return { rate: w / n, avgDay: w ? Math.round(d / w) : null }; }

const out = {
  islands: islands(),
  normal: winRate({}), easy: winRate({ difficulty: 'easy' }), hard: winRate({ difficulty: 'hard' }),
  idle: play({ smart: false }), idleDays: play({ smart: false, days: 400 }),
  short: play({ goal: 20 }), tight: winRate({ days: 50 }), fast: winRate({ every: 1 }), casualEasy: winRate({ every: 3, difficulty: 'easy' }), casual: winRate({ every: 3 }), casualHard: winRate({ every: 3, difficulty: 'hard' }), slow: winRate({ every: 5 }),
  starve: (() => { const c = new City({ seed: 2 }); c.res.food = 0; const p0 = c.pop; for (let i = 0; i < 12; i++) c.tick(); return { before: p0, after: c.pop, starving: c.starving }; })(),
  rules: (() => {
    const c = new City({ seed: 2 }); const f = [...c.cells.values()].find((x) => x.t === 'forest'), w = [...c.cells.values()].find((x) => x.t === 'water'), g = [...c.cells.values()].find((x) => x.t === 'grass' && !x.b);
    c.res = { wood: 99, stone: 99, food: 99, coins: 999 };
    return { farmOnForest: c.canBuild('farm', f.q, f.r), lumberOnGrass: c.canBuild('lumber', g.q, g.r), anyOnWater: c.canBuild('house', w.q, w.r), houseOnGrass: c.canBuild('house', g.q, g.r), lumberOnForest: c.canBuild('lumber', f.q, f.r), offIsland: c.canBuild('house', 99, 99), onHub: c.canBuild('house', 0, 0) };
  })(),
  spend: (() => { const c = new City({ seed: 2 }); const g = [...c.cells.values()].find((x) => x.t === 'grass' && !x.b); const w0 = c.res.wood; c.build('house', g.q, g.r); const ok = c.res.wood < w0; c.demolish(g.q, g.r); return { spent: ok, refunded: c.res.wood > w0 - 8 && c.cell(g.q, g.r).b === null }; })(),
  adjacency: (() => { const c = new City({ seed: 2 }); c.res = { wood: 999, stone: 999, food: 999, coins: 999 };
    const free = (a, b) => { const q = c.cell(a, b); return q && q.t === 'grass' && !q.b; };
    const m = [...c.cells.values()].find((x) => free(x.q, x.r) && neighbours(x.q, x.r).some(([a, b]) => free(a, b)));
    c.build('market', m.q, m.r); const base = c.rates().coins; const [a, b] = neighbours(m.q, m.r).find(([a, b]) => free(a, b)); c.build('house', a, b); return { gained: +(c.rates().coins - base).toFixed(2) }; })(),
  save: (() => { const a = new City({ seed: 4 }); const g = [...a.cells.values()].find((x) => x.t === 'grass' && !x.b); a.build('house', g.q, g.r); for (let i = 0; i < 5; i++) a.tick(); const b = City.load(JSON.parse(JSON.stringify(a.save()))); return a.pop === b.pop && a.day === b.day && b.cell(g.q, g.r).b === 'house' && b.res.wood === a.res.wood; })(),
  hex: (() => { let ok = true; for (const [q, r] of disc(5)) { const w = toWorld(q, r, 2), [a, b] = fromWorld(w.x, w.z, 2); if (a !== q || b !== r) ok = false; } return ok && [...disc(6)].length === 127; })(),
};
console.log(JSON.stringify(out));
if (process.env.DEBUG_CITY) { for (const ev of [1, 2, 3]) { const c = new City({ seed: 3 }); let n = 0; const log = []; while (!c.won && !c.lost && n++ < 400) { if (c.day % ev === 0) bot(c, {}); c.tick(); if (c.day % 15 === 0) log.push(`d${c.day} pop${c.pop}/${c.housing()} f${Math.round(c.res.food)} w${Math.round(c.res.wood)} s${Math.round(c.res.stone)} c${Math.round(c.res.coins)} b${c.built}`); } console.error('every', ev, c.won, c.day, log.join(' | ')); } }
