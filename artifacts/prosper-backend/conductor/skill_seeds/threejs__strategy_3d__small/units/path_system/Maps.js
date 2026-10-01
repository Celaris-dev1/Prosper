// Maps are data: a grid size and axis-aligned waypoints (cells). Everything else (the walked path, buildable cells,
// scenery) is derived, so a new map is one entry here and tests/js/td_sim.mjs checks it.
import { rng } from '../runtime/index.js';

export const CELL = 2;                                   // world units per grid cell

export const MAPS = [
  { id: 'meadow', name: 'Meadow Run', w: 16, h: 11, seed: 3, waypoints: [[0, 2], [12, 2], [12, 5], [3, 5], [3, 8], [15, 8]], sky: 0x9fd0ff, fog: 0xbfe0ff },
  { id: 'switchback', name: 'Switchback', w: 16, h: 11, seed: 8, waypoints: [[0, 1], [14, 1], [14, 4], [1, 4], [1, 7], [14, 7], [14, 9], [15, 9]], sky: 0xffc9a0, fog: 0xffd9b8 },
  { id: 'spiral', name: 'The Spiral', w: 14, h: 12, seed: 5, waypoints: [[0, 0], [13, 0], [13, 11], [2, 11], [2, 3], [10, 3], [10, 8], [5, 8]], sky: 0xa9b8ff, fog: 0xc4cdff },
];

// Ordered list of [gx, gy] cells from the spawn to the base
export function pathCells(map) {
  const out = [];
  for (let i = 0; i < map.waypoints.length - 1; i++) {
    const [ax, ay] = map.waypoints[i], [bx, by] = map.waypoints[i + 1];
    if (ax !== bx && ay !== by) throw new Error(`map ${map.id}: waypoint ${i} is not axis-aligned`);
    const dx = Math.sign(bx - ax), dy = Math.sign(by - ay);
    for (let x = ax, y = ay; ; x += dx, y += dy) { if (!out.length || out[out.length - 1][0] !== x || out[out.length - 1][1] !== y) out.push([x, y]); if (x === bx && y === by) break; }
  }
  return out;
}

// { path, onPath: Set('x,y'), scenery: [{gx, gy, kind}] , blocked: Set }, deterministic from map.seed
export function layout(map) {
  const path = pathCells(map), onPath = new Set(path.map(([x, y]) => x + ',' + y)), R = rng(map.seed * 977 + 13);
  const scenery = [], blocked = new Set();
  for (let y = 0; y < map.h; y++) for (let x = 0; x < map.w; x++) {
    const key = x + ',' + y; if (onPath.has(key)) continue;
    const near = [[1, 0], [-1, 0], [0, 1], [0, -1]].some(([dx, dy]) => onPath.has((x + dx) + ',' + (y + dy)));
    if (near) { if (R() > 0.93) scenery.push({ gx: x, gy: y, kind: 'detail-rocks', small: true }); continue; }   // keep the cells beside the path buildable
    const r = R();
    if (r < 0.13) { scenery.push({ gx: x, gy: y, kind: r < 0.07 ? 'tile-tree' : r < 0.1 ? 'tile-rock' : 'tile-crystal' }); blocked.add(key); }
    else if (r < 0.2) scenery.push({ gx: x, gy: y, kind: r < 0.16 ? 'detail-tree' : 'detail-crystal', small: true });
  }
  return { path, onPath, scenery, blocked };
}

export function buildableCells(map) {
  const L = layout(map), out = [];
  for (let y = 0; y < map.h; y++) for (let x = 0; x < map.w; x++) { const k = x + ',' + y; if (!L.onPath.has(k) && !L.blocked.has(k)) out.push([x, y]); }
  return out;
}
