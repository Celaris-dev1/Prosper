// Mini golf: every hole parses into valid tiles, the physics behaves, and a search bot holes out on every hole near par.
import { HOLES, buildHole, route, T, CUP_R } from '../../conductor/skill_seeds/threejs__minigolf_3d__small/units/course/Holes.js';
import { makeBall, putt, step, simulate, PHYS, bladeDown } from '../../conductor/skill_seeds/threejs__minigolf_3d__small/units/physics/Ball.js';

const out = { holes: [], physics: {} };

// distance along the fairway route from a point to the cup (lower is better)
function score(hole, path, x, z) {
  let best = 1e9;
  for (let i = 0; i < path.length; i++) {
    const p = path[i], rest = (path.length - 1 - i) * T, d = Math.hypot(p.x - x, p.z - z);
    if (d < T * 0.75) best = Math.min(best, rest + d);
  }
  return best === 1e9 ? Math.hypot(hole.cup.x - x, hole.cup.z - z) * 3 : best;
}

for (const def of HOLES) {
  const hole = buildHole(def), path = route(hole);
  const r = { name: def.name, par: def.par, problems: hole.problems, cells: hole.cells.length, route: path.length, strokes: 0, sunk: false, tiles: [...new Set(hole.cells.map((c) => c.tile))] };
  let x = hole.tee.x, z = hole.tee.z, t = 0;
  for (let s = 0; s < def.par + 4 && !r.sunk; s++) {
    let best = null;
    for (let a = 0; a < 72; a++) for (let p = 1; p <= 20; p++) {
      const ang = a / 72 * Math.PI * 2, pw = p / 20, res = simulate(hole, x, z, ang, pw, t);
      const sc = res.sunk ? -1000 + pw : score(hole, path, res.x, res.z);
      if (!best || sc < best.sc) best = { sc, ang, pw, res };
    }
    r.strokes++; x = best.res.x; z = best.res.z; t += best.res.t + 1.5;
    if (best.res.sunk) r.sunk = true;
  }
  out.holes.push(r);
}

// physics checks
{
  const hole = buildHole(HOLES[0]);
  const b = makeBall(hole.tee.x, hole.tee.z); putt(b, 0, 0.15); let t = 0; while (b.moving && t < 20) { step(b, hole, 1 / 60, t); t += 1 / 60; }
  out.physics.softStops = !b.moving && !b.sunk && b.z < hole.tee.z;
  const w = makeBall(hole.tee.x, hole.tee.z); putt(w, Math.PI / 2, 1); t = 0; let maxX = -1e9;
  while (w.moving && t < 20) { step(w, hole, 1 / 60, t); t += 1 / 60; maxX = Math.max(maxX, w.x); }
  out.physics.wallHolds = maxX < hole.tee.x + T * 0.5 && w.events.some((e) => e[0] === 'wall');
  // a full-power putt straight at the cup from one tile away is too fast to drop
  const f = makeBall(hole.cup.x, hole.cup.z + T); putt(f, 0, 1); t = 0; while (f.moving && t < 20) { step(f, hole, 1 / 60, t); t += 1 / 60; }
  out.physics.fastLips = f.events.some((e) => e[0] === 'lip');
  const sim1 = simulate(hole, hole.tee.x, hole.tee.z, 0.3, 0.6, 0), sim2 = simulate(hole, hole.tee.x, hole.tee.z, 0.3, 0.6, 0);
  out.physics.deterministic = sim1.x === sim2.x && sim1.z === sim2.z;
  let down = 0; for (let i = 0; i < 1000; i++) down += bladeDown(i * PHYS.bladePeriod / 1000);
  out.physics.bladeShare = down / 1000;
  out.physics.cupR = CUP_R;
}
console.log(JSON.stringify(out));
