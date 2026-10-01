import { generate, distanceField, floorCount } from '../../conductor/skill_seeds/threejs__dungeon_3d__small/units/dungeon_system/Gen.js';
const out = { runs: [] };
for (let seed = 1; seed <= 60; seed++) for (const floor of [1, 2, 3]) {
  const d = generate({ seed, floor });
  const total = floorCount(d.cells);
  const reach = distanceField(d.cells, d.start.cx, d.start.cy);
  let reachable = 0, unreachableSpawns = 0;
  for (let y = 0; y < d.h; y++) for (let x = 0; x < d.w; x++) if (reach[y][x] >= 0) reachable++;
  for (const list of Object.values(d.spawns)) for (const p of list) if (!d.cells[p.y][p.x] || reach[p.y][p.x] < 0) unreachableSpawns++;
  const border = d.cells[0].some(Boolean) || d.cells[d.h - 1].some(Boolean) || d.cells.some((r) => r[0] || r[d.w - 1]);
  out.runs.push({ seed, floor, rooms: d.rooms.length, total, reachable, unreachableSpawns, border, exitDist: reach[d.exit.cy][d.exit.cx], keyDist: reach[d.keyRoom.cy][d.keyRoom.cx], enemies: d.spawns.enemies.length });
}
const a = generate({ seed: 5 }), b = generate({ seed: 5 }), c = generate({ seed: 6 });
out.deterministic = JSON.stringify([...a.cells.map((r) => [...r])]) === JSON.stringify([...b.cells.map((r) => [...r])]);
out.differs = JSON.stringify([...a.cells.map((r) => [...r])]) !== JSON.stringify([...c.cells.map((r) => [...r])]);
console.log(JSON.stringify(out));
