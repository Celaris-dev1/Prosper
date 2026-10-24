// PUTT PARK: the course. Each hole is a small ASCII grid (x = column, z = row, +z toward the camera at the tee), turned
// into fairway cells, wall segments and kit tiles here. Pure data and maths, no three.js, so the physics tests and the
// solver bot run headless on exactly what the game draws.
//
//   .  nothing          #  fairway        S  tee              H  cup
//   o  bump (open cell) d  diamond post   b  pill post (lane)  h  hump across the lane
//   w  windmill (lane)  c  castle tunnel (lane)
// "lane" pieces sit on a straight cell (walls on two opposite sides) and turn with it.

export const T = 4;                    // world units per tile (the kit's tiles are 1 x 1, drawn 4x)
export const WALL = 0.4 * T;           // inner face of an edge wall, from the cell centre
export const CUP_R = 0.075 * T;        // cup radius
export const BALL_R = 0.035 * T;       // ball radius

export const HOLES = [
  { name: 'First Tee', par: 2, rows: [
    '.H.',
    '.#.',
    '.#.',
    '.#.',
    '.S.'] },
  { name: 'Dogleg', par: 3, rows: [
    'H##',
    '..#',
    '..#',
    '..#',
    '..S'] },
  { name: 'Moguls', par: 3, rows: [
    '###',
    '#H#',
    '###',
    '#o#',
    '#o#',
    '###',
    '.S.'] },
  { name: 'The Windmill', par: 3, rows: [
    '.H.',
    '.#.',
    '.w.',
    '.#.',
    '.#.',
    '.S.'] },
  { name: 'Serpentine', par: 4, rows: [
    'H#..',
    '.#..',
    '.##.',
    '..#.',
    '..##',
    '...S'] },
  { name: 'Castle Hill', par: 3, rows: [
    '.H.',
    '.#.',
    '.c.',
    '.#.',
    '.h.',
    '.#.',
    '.S.'] },
  { name: 'Diamond Garden', par: 3, rows: [
    '#####',
    '##H##',
    '#d#d#',
    '##d##',
    '#####',
    '..S..'] },
  { name: 'Pill Alley', par: 3, rows: [
    '.H.',
    '.#.',
    '.b.',
    '.#.',
    '.b.',
    '.#.',
    '.S.'] },
  { name: 'Grand Loop', par: 4, rows: [
    'H#.....',
    '.#.....',
    '.w.....',
    '.#####.',
    '.....#.',
    '.....h.',
    '.....#.',
    '.....S.'] },
];

const FAIR = new Set(['#', 'S', 'H', 'o', 'd', 'b', 'h', 'w', 'c']);
const LANE = new Set(['b', 'h', 'w', 'c']);
export const DIRS = { N: [0, -1], E: [1, 0], S: [0, 1], W: [-1, 0] };
// rotating a kit tile by +90 deg about Y turns its east wall north, north west, west south, south east
const ROT = { E: 'N', N: 'W', W: 'S', S: 'E' };
const rotSet = (set, k) => { let s = [...set]; for (let i = 0; i < k; i++) s = s.map((d) => ROT[d]); return new Set(s); };
const same = (a, b) => a.size === b.size && [...a].every((x) => b.has(x));
const BASE = { straight: ['E', 'W'], corner: ['E', 'S'], end: ['E', 'W', 'S'], side: ['E'], open: [], 'hole-square': ['E', 'W', 'S'], 'hole-open': [] };

/** Rotation (0..3 quarter turns) that gives a tile with walls `base` the walls `want`, or -1. */
export function rotationFor(base, want) {
  for (let k = 0; k < 4; k++) if (same(rotSet(new Set(base), k), want)) return k;
  return -1;
}

/** Parse a hole: cells keyed "x,z" with walls, the tee and cup positions (world units), wall segments, tile picks. */
export function buildHole(def) {
  const rows = def.rows, H = rows.length, W = Math.max(...rows.map((r) => r.length));
  const at = (x, z) => (z >= 0 && z < H && x >= 0 && x < W ? rows[z][x] || '.' : '.');
  const fair = (x, z) => FAIR.has(at(x, z));
  const ox = -(W - 1) / 2 * T, oz = -(H - 1) / 2 * T;     // centre the hole on the origin
  const cells = [], segs = [], problems = [];
  let tee = null, cup = null;
  for (let z = 0; z < H; z++) for (let x = 0; x < W; x++) {
    const ch = at(x, z); if (!FAIR.has(ch)) continue;
    const cx = ox + x * T, cz = oz + z * T, walls = new Set();
    for (const [d, [dx, dz]] of Object.entries(DIRS)) if (!fair(x + dx, z + dz)) walls.add(d);
    const cell = { x, z, cx, cz, ch, walls, tile: 'open', rot: 0, lane: null, piece: null };
    // lane pieces need a straight cell; the lane runs between the two walls
    if (LANE.has(ch)) {
      if (same(walls, new Set(['E', 'W']))) cell.lane = 'z'; else if (same(walls, new Set(['N', 'S']))) cell.lane = 'x';
      else problems.push(`${def.name}: '${ch}' at ${x},${z} is not on a straight cell`);
    }
    pickTile(cell, problems, def.name, (dx, dz) => fair(x + dx, z + dz));
    if (ch === 'S') tee = { x: cx, z: cz };
    if (ch === 'H') cup = { x: cx, z: cz };
    for (const d of walls) segs.push(wallSeg(cx, cz, d));
    cells.push(cell);
  }
  if (!tee) problems.push(`${def.name}: no tee`);
  if (!cup) problems.push(`${def.name}: no cup`);
  const posts = [];
  for (const c of cells) {
    if (c.ch === 'd') posts.push({ x: c.cx, z: c.cz, r: 0.2 * T });
    if (c.ch === 'b') { const h = 0.18 * T, r = 0.055 * T; posts.push(c.lane === 'z' ? { x: c.cx, z: c.cz, r, ax: 0, az: h } : { x: c.cx, z: c.cz, r, ax: h, az: 0 }); }
  }
  return { name: def.name, par: def.par, cells, segs, posts, tee, cup, size: { w: W * T, h: H * T }, problems,
    cellAt(wx, wz) { const x = Math.round((wx - ox) / T), z = Math.round((wz - oz) / T); return FAIR.has(at(x, z)) ? cells.find((c) => c.x === x && c.z === z) : null; } };
}

function pickTile(cell, problems, name, fairAt) {
  const w = cell.walls, put = (tile, base) => { const k = rotationFor(base ?? BASE[tile], w); if (k < 0) return false; cell.tile = tile; cell.rot = k; return true; };
  if (cell.ch === 'H') {
    if (!(put('hole-open') || put('hole-square'))) problems.push(`${name}: cup at ${cell.x},${cell.z} needs 0 or 3 walls`);
    return;
  }
  if (cell.lane) {
    const k = cell.lane === 'z' ? 0 : 1;   // all lane pieces have their walls east and west at rotation 0
    cell.rot = k; cell.tile = { b: 'obstacle-block', h: 'hill-round', w: 'straight', c: 'straight' }[cell.ch];
    cell.piece = { w: 'windmill', c: 'castle' }[cell.ch] || null;
    return;
  }
  if (cell.ch === 'o' && w.size === 0) { cell.tile = 'bump'; return; }
  if (cell.ch === 'd' && w.size === 0) { cell.tile = 'obstacle-diamond'; return; }
  if (cell.ch === 'S' && same(w, new Set(['E', 'W']))) { cell.tile = 'start'; return; }
  if (cell.ch === 'S' && same(w, new Set(['N', 'S']))) { cell.tile = 'start'; cell.rot = 1; return; }
  if (w.size === 0) {
    // an inner corner post where the diagonal is empty but both sides are open
    const diag = [['N', 'E', 1, -1], ['E', 'S', 1, 1], ['S', 'W', -1, 1], ['W', 'N', -1, -1]].find(([, , dx, dz]) => !fairAt(dx, dz));
    if (diag) { cell.tile = 'inner-corner'; cell.rot = { NE: 0, WN: 1, SW: 2, ES: 3 }[diag[0] + diag[1]] ?? 0; return; }
    cell.tile = 'open'; return;
  }
  for (const t of ['side', 'straight', 'corner', 'end']) if (put(t)) return;
  problems.push(`${name}: cell ${cell.x},${cell.z} has four walls`);
}

// the inner face of a wall as a segment spanning the whole cell edge (ends act as round posts in the physics)
function wallSeg(cx, cz, d) {
  const h = T / 2, f = WALL;
  if (d === 'E') return { ax: cx + f, az: cz - h, bx: cx + f, bz: cz + h, nx: -1, nz: 0 };
  if (d === 'W') return { ax: cx - f, az: cz - h, bx: cx - f, bz: cz + h, nx: 1, nz: 0 };
  if (d === 'N') return { ax: cx - h, az: cz - f, bx: cx + h, bz: cz - f, nx: 0, nz: 1 };
  return { ax: cx - h, az: cz + f, bx: cx + h, bz: cz + f, nx: 0, nz: -1 };
}

/** Shortest fairway path from tee to cup as cell centres (the solver bot aims along it). */
export function route(hole) {
  const key = (c) => c.x + ',' + c.z, by = new Map(hole.cells.map((c) => [key(c), c]));
  const start = hole.cells.find((c) => c.ch === 'S'), goal = hole.cells.find((c) => c.ch === 'H');
  const prev = new Map([[key(start), null]]), q = [start];
  while (q.length) {
    const c = q.shift(); if (c === goal) break;
    for (const [d, [dx, dz]] of Object.entries(DIRS)) {
      if (c.walls.has(d)) continue;
      const n = by.get((c.x + dx) + ',' + (c.z + dz)); if (n && !prev.has(key(n))) { prev.set(key(n), c); q.push(n); }
    }
  }
  const out = []; for (let c = goal; c; c = prev.get(key(c))) out.unshift({ x: c.cx, z: c.cz });
  return out;
}
