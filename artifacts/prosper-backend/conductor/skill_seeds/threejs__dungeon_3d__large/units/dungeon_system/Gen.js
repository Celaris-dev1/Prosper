// Seeded dungeon generator (pure logic, no rendering). BSP-style rooms joined by L-shaped corridors, then:
//   start room (first), exit room (farthest by walking distance), key room (a room on the way, off the main line when
//   possible), enemy / chest / potion / coin / trap spawn points. Always connected: a flood fill proves it in tests.
import { rng } from '../runtime/index.js';

export const TILE = { WALL: 0, FLOOR: 1 };

export function generate({ seed = 1, w = 44, h = 44, rooms = 9, floor = 1 } = {}) {
  const R = rng(seed * 7919 + floor * 104729);
  const cells = Array.from({ length: h }, () => new Uint8Array(w));            // 0 = wall
  const list = [];
  let tries = 0;
  while (list.length < rooms && tries++ < 400) {
    const rw = 5 + Math.floor(R() * 6), rh = 5 + Math.floor(R() * 6);
    const x = 2 + Math.floor(R() * (w - rw - 4)), y = 2 + Math.floor(R() * (h - rh - 4));
    if (list.some((o) => x < o.x + o.w + 2 && x + rw + 2 > o.x && y < o.y + o.h + 2 && y + rh + 2 > o.y)) continue;
    list.push({ x, y, w: rw, h: rh, cx: x + (rw >> 1), cy: y + (rh >> 1), id: list.length });
  }
  for (const r of list) for (let j = r.y; j < r.y + r.h; j++) for (let i = r.x; i < r.x + r.w; i++) cells[j][i] = TILE.FLOOR;
  // join rooms in sequence (sorted along a path), then add a couple of extra loops
  const order = [list[0]], rest = list.slice(1);
  while (rest.length) {
    const last = order[order.length - 1];
    rest.sort((a, b) => Math.hypot(a.cx - last.cx, a.cy - last.cy) - Math.hypot(b.cx - last.cx, b.cy - last.cy));
    order.push(rest.shift());
  }
  const carve = (a, b) => {
    let x = a.cx, y = a.cy;
    const horizFirst = R() > 0.5;
    const step = (axis) => { while (axis === 'x' ? x !== b.cx : y !== b.cy) { if (axis === 'x') x += Math.sign(b.cx - x); else y += Math.sign(b.cy - y); for (let dj = 0; dj <= 1; dj++) for (let di = 0; di <= 1; di++) cells[y + dj][x + di] = TILE.FLOOR; } };
    if (horizFirst) { step('x'); step('y'); } else { step('y'); step('x'); }
  };
  for (let i = 0; i + 1 < order.length; i++) carve(order[i], order[i + 1]);
  for (let k = 0; k < 2 && order.length > 4; k++) carve(order[Math.floor(R() * order.length)], order[Math.floor(R() * order.length)]);

  const dist = distanceField(cells, order[0].cx, order[0].cy);
  const byDist = [...order].sort((a, b) => dist[b.cy][b.cx] - dist[a.cy][a.cx]);
  const start = order[0], exit = byDist[0];
  const keyRoom = order.filter((r) => r !== start && r !== exit).sort((a, b) => dist[b.cy][b.cx] - dist[a.cy][a.cx])[Math.floor(order.length / 4)] || order[1];
  const spawns = { enemies: [], chests: [], potions: [], coins: [], traps: [] };
  for (const r of order) {
    if (r === start) { spawns.potions.push(at(R, r)); continue; }
    const n = r === exit ? 1 + floor : (R() > 0.4 ? 1 : 0) + (floor > 1 && R() > 0.55 ? 1 : 0);
    for (let i = 0; i < n; i++) spawns.enemies.push({ ...at(R, r), room: r.id });
    if (R() > 0.55) spawns.chests.push(at(R, r));
    if (R() > 0.5) spawns.potions.push(at(R, r));
    for (let i = 0; i < 2 + Math.floor(R() * 3); i++) spawns.coins.push(at(R, r));
    if (r !== exit && R() > 0.6) spawns.traps.push(at(R, r));
  }
  return { w, h, cells, rooms: order, start, exit, keyRoom, dist, spawns, seed, floor };
}

function at(R, r) { return { x: r.x + 1 + Math.floor(R() * Math.max(1, r.w - 2)), y: r.y + 1 + Math.floor(R() * Math.max(1, r.h - 2)) }; }

// Walking distance (in cells, 4-neighbour) from (sx, sy) to every floor cell; -1 for walls and unreachable cells.
export function distanceField(cells, sx, sy) {
  const h = cells.length, w = cells[0].length, d = Array.from({ length: h }, () => new Int16Array(w).fill(-1));
  const q = [[sx, sy]]; d[sy][sx] = 0;
  for (let i = 0; i < q.length; i++) {
    const [x, y] = q[i];
    for (const [dx, dy] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
      const nx = x + dx, ny = y + dy;
      if (nx >= 0 && ny >= 0 && nx < w && ny < h && cells[ny][nx] && d[ny][nx] < 0) { d[ny][nx] = d[y][x] + 1; q.push([nx, ny]); }
    }
  }
  return d;
}

export function floorCount(cells) { let n = 0; for (const row of cells) for (const c of row) n += c; return n; }
