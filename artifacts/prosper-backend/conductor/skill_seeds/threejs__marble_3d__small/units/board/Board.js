// TILT TRAIL: the marble game as pure logic. A level is a grid of tiles floating in the sky; the player tilts the
// world and the marble rolls under gravity: down ramps, round bumpers, along conveyors, sliding on ice, off the edge.
// Levels are ASCII so they can be read and edited by hand, and a path-following bot proves every level can be finished.
//
// Tiles ('rows'):  . void   # floor   S start   G goal   * gem   W wall block   o bumper   / ramp (slopes between the
// heights of its neighbours)   < > ^ v conveyors   i ice.   'heights' (optional, same shape) gives each tile's floor
// height in steps of STEP, digits 0-9; missing means 0. Column i, row j has its centre at x = i*T, z = j*T.

export const T = 4, STEP = 1.0;
export const BALL = { r: 0.6, g: 32, maxTilt: 0.24, friction: 0.55, iceFriction: 0.08, maxSpeed: 24, conveyor: 4.5, bumper: 11, fallY: -18 };

export const LEVELS = [
  { name: 'First Roll', time: 45, rails: true, rows: [
    '.###.',
    '.#G#.',
    '.#*#.',
    '.###.',
    '.#*#.',
    '.###.',
    '.#S#.',
    '.###.'] },
  { name: 'Dog Leg', time: 50, rails: true, rows: [
    '#####....',
    '#G**#....',
    '###.#....',
    '..#.#....',
    '..#*######',
    '..#......#',
    '..######*#',
    '.......#S#',
    '.......###'] },
  { name: 'The Plank', time: 50, rows: [
    '.###.',
    '.#G#.',
    '.###.',
    '..#..',
    '..*..',
    '..#..',
    '..#..',
    '..*..',
    '..#..',
    '.###.',
    '.#S#.',
    '.###.'] },
  { name: 'Down the Steps', time: 60, rows: [
    '#####',
    '##G##',
    '#####',
    '..#..',
    '..#..',
    '..*..',
    '#####',
    '#####',
    '..#..',
    '..*..',
    '#####',
    '##S##',
    '#####'],
    heights: [
    '00000',
    '00000',
    '00000',
    '..0..',
    '..1..',
    '..1..',
    '11111',
    '11111',
    '..2..',
    '..2..',
    '22222',
    '22222',
    '22222'] },
  { name: 'Up and Over', time: 60, rows: [
    '#####',
    '#*G*#',
    '#####',
    '..#..',
    '..#..',
    '..#..',
    '..*..',
    '..#..',
    '..#..',
    '#####',
    '##S##',
    '#####'],
    heights: [
    '00000',
    '00000',
    '00000',
    '..0..',
    '..0..',
    '../..',
    '..1..',
    '../..',
    '..0..',
    '00000',
    '00000',
    '00000'] },
  { name: 'Pinball', time: 60, rows: [
    '#######',
    '#o#G#o#',
    '#######',
    '##o*o##',
    '#######',
    '#o#*#o#',
    '#######',
    '##o#o##',
    '#######',
    '###S###',
    '#######'] },
  { name: 'Conveyor Belt', time: 60, rows: [
    '.#####.',
    '.##G##.',
    '.#####.',
    '...#...',
    '..>>>..',
    '...#...',
    '..<<<..',
    '...*...',
    '..>>>..',
    '...#...',
    '.#####.',
    '.##S##.',
    '.#####.'] },
  { name: 'Black Ice', time: 60, rows: [
    '#####',
    '#*G*#',
    '#####',
    '.#i#.',
    '.iii.',
    '.iii.',
    '.i*i.',
    '.iii.',
    '.#i#.',
    '#####',
    '##S##',
    '#####'] },
  { name: 'Switchback', time: 75, rows: [
    '####......',
    '#G*#......',
    '#..#......',
    '#..####...',
    '#.....#...',
    '#.....#...',
    '##*#o##...',
    '...#......',
    '...#..###.',
    '...####S#.',
    '......###.'],
    heights: [
    '0000......',
    '0000......',
    '0..0......',
    '0..0000...',
    '0...../...',
    '0.....1...',
    '1111111...',
    '...1......',
    '...1..222.',
    '...1/2222.',
    '......222.'] },
  { name: 'Sky Gauntlet', time: 90, rows: [
    '.#####.',
    '.#*G*#.',
    '.#####.',
    '...#...',
    '..iii..',
    '..i*i..',
    '..iii..',
    '...#...',
    '..<<<..',
    '...#...',
    '.#o#o#.',
    '.#####.',
    '...#...',
    '...*...',
    '..>>>..',
    '...#...',
    '.#####.',
    '.##S##.',
    '.#####.'],
    heights: [
    '.00000.',
    '.00000.',
    '.00000.',
    '...0...',
    '..000..',
    '..000..',
    '..000..',
    '.../...',
    '..111..',
    '...1...',
    '.11111.',
    '.11111.',
    '.../...',
    '...2...',
    '..222..',
    '...2...',
    '.22222.',
    '.22222.',
    '.22222.'] },
];

const WALK = new Set(['#', 'S', 'G', '*', '/', '<', '>', '^', 'v', 'i']);

export class Level {
  constructor(def) {
    // a '/' in the heights map marks a ramp tile too, so a level can keep its tile art and draw ramps in the heights
    this.def = def; this.rows = def.rows.map((r, j) => [...r].map((c, i) => (def.heights && def.heights[j] && def.heights[j][i] === '/' && c === '#' ? '/' : c)).join('')); this.h = def.rows.length; this.w = Math.max(...def.rows.map((r) => r.length)); this.rails = !!def.rails;
    this.gems = []; this.bumpers = []; this.start = null; this.goal = null;
    for (let j = 0; j < this.h; j++) for (let i = 0; i < this.w; i++) {
      const c = this.at(i, j), x = i * T, z = j * T;
      if (c === 'S') this.start = { i, j, x, z };
      else if (c === 'G') this.goal = { i, j, x, z };
      else if (c === '*') this.gems.push({ i, j, x, z, y: this.cellTop(i, j) + 1.1, got: false });
      else if (c === 'o') this.bumpers.push({ i, j, x, z, r: 0.95 });
    }
  }
  at(i, j) { return (this.rows[j] && this.rows[j][i]) || '.'; }
  level(i, j) { const r = this.def.heights && this.def.heights[j], d = r && r[i]; return d >= '0' && d <= '9' ? +d * STEP : 0; }
  walkable(i, j) { return WALK.has(this.at(i, j)) || this.at(i, j) === 'o'; }
  /** The top of a tile's floor at its centre (walls stand 2 steps above their floor). */
  cellTop(i, j) { const c = this.at(i, j); if (c === '.') return null; if (c === 'W') return this.level(i, j) + STEP * 2; if (c === '/') return this.floorAt(i * T, j * T); return this.level(i, j); }
  /** A ramp tile slopes between the heights of its two opposite neighbours (north-south if they differ, else west-east). */
  ramp(i, j) {
    const hN = this.level(i, j - 1), hS = this.level(i, j + 1), hW = this.level(i - 1, j), hE = this.level(i + 1, j);
    const ns = this.walkable(i, j - 1) && this.walkable(i, j + 1) && hN !== hS;
    return ns ? { axis: 'z', a: hN, b: hS } : { axis: 'x', a: hW, b: hE };
  }
  /** Floor height under a world point, or null over the void. */
  floorAt(x, z) {
    const i = Math.round(x / T), j = Math.round(z / T), c = this.at(i, j);
    if (c === '.') return null;
    if (c === 'W') return this.level(i, j) + STEP * 2;
    if (c === '/') { const r = this.ramp(i, j), u = ((r.axis === 'z' ? z - j * T : x - i * T) / T) + 0.5; return r.a + (r.b - r.a) * Math.max(0, Math.min(1, u)); }
    return this.level(i, j);
  }
  slope(x, z) { const i = Math.round(x / T), j = Math.round(z / T); if (this.at(i, j) !== '/') return [0, 0]; const r = this.ramp(i, j), s = (r.b - r.a) / T; return r.axis === 'z' ? [0, s] : [s, 0]; }
  tile(x, z) { return this.at(Math.round(x / T), Math.round(z / T)); }

  /** Shortest tile path start to goal: moves go to the same height, down a drop, or along a ramp. */
  path() {
    const key = (i, j) => j * this.w + i, prev = new Map(), q = [[this.start.i, this.start.j]]; prev.set(key(this.start.i, this.start.j), null);
    const top = (i, j) => this.at(i, j) === '/' ? null : this.level(i, j);
    while (q.length) {
      const [i, j] = q.shift(); if (i === this.goal.i && j === this.goal.j) break;
      for (const [di, dj] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const a = i + di, b = j + dj; if (!WALK.has(this.at(a, b)) || prev.has(key(a, b))) continue;
        const ha = top(i, j), hb = top(a, b);
        if (ha !== null && hb !== null && hb > ha + 0.01) continue;                               // a step up is a wall
        if (this.at(a, b) === '/') { const r = this.ramp(a, b); if ((r.axis === 'z') !== (dj !== 0)) continue; }   // ramps run one way
        prev.set(key(a, b), [i, j]); q.push([a, b]);
      }
    }
    const out = []; let cur = [this.goal.i, this.goal.j]; if (!prev.has(key(...cur))) return null;
    while (cur) { out.unshift({ i: cur[0], j: cur[1], x: cur[0] * T, z: cur[1] * T }); cur = prev.get(key(...cur)); }
    return out;
  }
}

/** The marble. tilt is the world tilt as an {x, z} vector (each in -maxTilt..maxTilt) pointing the way it rolls. */
export class Marble {
  constructor(level) { this.reset(level); }
  reset(level) {
    this.level = level; const s = level.start;
    Object.assign(this, { x: s.x, z: s.z, y: level.floorAt(s.x, s.z) + BALL.r, vx: 0, vz: 0, vy: 0, air: false, fell: false, done: false, gems: 0, events: [], t: 0, spinX: 0, spinZ: 0 });
    for (const g of level.gems) g.got = false;
  }
  step(dt, tilt) {
    if (this.fell || this.done) return;
    this.t += dt; const L = this.level, r = BALL.r;
    const tx = Math.max(-BALL.maxTilt, Math.min(BALL.maxTilt, tilt.x)), tz = Math.max(-BALL.maxTilt, Math.min(BALL.maxTilt, tilt.z));
    if (this.air) {
      this.vy -= BALL.g * dt; this.y += this.vy * dt;
      this.vx += BALL.g * Math.sin(tx) * 0.25 * dt; this.vz += BALL.g * Math.sin(tz) * 0.25 * dt;     // a little air control
    } else {
      const tileC = L.tile(this.x, this.z), [sx, sz] = L.slope(this.x, this.z);
      let ax = BALL.g * (Math.sin(tx) - sx * 0.7), az = BALL.g * (Math.sin(tz) - sz * 0.7);
      const conv = { '<': [-1, 0], '>': [1, 0], '^': [0, -1], 'v': [0, 1] }[tileC]; if (conv) { ax += conv[0] * BALL.conveyor; az += conv[1] * BALL.conveyor; }
      this.vx += ax * dt; this.vz += az * dt;
      const f = tileC === 'i' ? BALL.iceFriction : BALL.friction, k = Math.max(0, 1 - f * dt); this.vx *= k; this.vz *= k;
    }
    const sp = Math.hypot(this.vx, this.vz); if (sp > BALL.maxSpeed) { this.vx *= BALL.maxSpeed / sp; this.vz *= BALL.maxSpeed / sp; }
    this.x += this.vx * dt; this.z += this.vz * dt;
    this.collide();
    // floor: follow it, step off edges, land from the air
    const fy = L.floorAt(this.x, this.z);
    if (!this.air) {
      if (fy === null || fy < this.y - r - 0.25) { this.air = true; this.vy = 0; }
      else this.y = fy + r;
    } else if (fy !== null && this.y - r <= fy && this.y - r > fy - 0.8) {
      this.y = fy + r; if (this.vy < -6) this.events.push(['land', -this.vy]); this.vy = Math.abs(this.vy) > 6 ? -this.vy * 0.25 : 0; if (this.vy < 1) { this.vy = 0; this.air = false; }
    }
    if (this.y < BALL.fallY) { this.fell = true; this.events.push(['fall']); return; }
    this.spinX += this.vz * dt / r; this.spinZ -= this.vx * dt / r;
    // gems and the goal
    for (const g of L.gems) if (!g.got && Math.hypot(g.x - this.x, g.z - this.z) < 1.3 && Math.abs(g.y - this.y) < 2) { g.got = true; this.gems++; this.events.push(['gem']); }
    const G = L.goal; if (!this.air && Math.hypot(G.x - this.x, G.z - this.z) < 1.5) { this.done = true; this.events.push(['goal']); }
  }
  // walls, steps up, rails and bumpers: push the marble out and bounce
  collide() {
    const L = this.level, r = BALL.r, ci = Math.round(this.x / T), cj = Math.round(this.z / T);
    for (let j = cj - 1; j <= cj + 1; j++) for (let i = ci - 1; i <= ci + 1; i++) {
      if (i === ci && j === cj && L.at(i, j) !== 'W') continue;
      const c = L.at(i, j), top = c === '.' ? null : L.cellTop(i, j);
      const block = c === '.' ? (L.rails && WALK.has(L.at(ci, cj))) : (c !== '/' && top > this.y - r + 0.35);
      if (!block) continue;
      const nx = Math.max(i * T - T / 2, Math.min(i * T + T / 2, this.x)), nz = Math.max(j * T - T / 2, Math.min(j * T + T / 2, this.z));
      const dx = this.x - nx, dz = this.z - nz, d = Math.hypot(dx, dz);
      if (d < r && d > 1e-6) {
        const ux = dx / d, uz = dz / d; this.x = nx + ux * r; this.z = nz + uz * r;
        const vn = this.vx * ux + this.vz * uz; if (vn < 0) { this.vx -= 1.5 * vn * ux; this.vz -= 1.5 * vn * uz; if (-vn > 3) this.events.push(['wall', -vn]); }
      }
    }
    for (const b of L.bumpers) {
      const dx = this.x - b.x, dz = this.z - b.z, d = Math.hypot(dx, dz), min = b.r + r;
      if (d < min && d > 1e-6 && Math.abs(L.level(b.i, b.j) + r - this.y) < 1.5) {
        const ux = dx / d, uz = dz / d; this.x = b.x + ux * min; this.z = b.z + uz * min;
        const vn = this.vx * ux + this.vz * uz; this.vx -= 2 * vn * ux; this.vz -= 2 * vn * uz;
        const out = this.vx * ux + this.vz * uz; if (out < BALL.bumper) { this.vx += (BALL.bumper - out) * ux * 0.6; this.vz += (BALL.bumper - out) * uz * 0.6; }
        this.events.push(['bump', b]);
      }
    }
  }
}

/** A careful player for tests and the attract demo: follow the tile path, braking into turns and onto narrow tiles. */
export function botTilt(m, path, state) {
  if (!path || !path.length) return { x: 0, z: 0 };
  state.k = state.k || 0;
  while (state.k < path.length - 1 && Math.hypot(path[state.k].x - m.x, path[state.k].z - m.z) < 1.6) state.k++;
  // look a tile further ahead on straight runs
  let tgt = path[state.k]; const nxt = path[state.k + 1];
  if (nxt && path[state.k - 1] && (nxt.i - tgt.i === tgt.i - path[state.k - 1].i) && (nxt.j - tgt.j === tgt.j - path[state.k - 1].j)) tgt = nxt;
  const dx = tgt.x - m.x, dz = tgt.z - m.z, d = Math.hypot(dx, dz) || 1;
  const L = m.level, narrow = (p) => !L.walkable(p.i - 1, p.j) || !L.walkable(p.i + 1, p.j) || !L.walkable(p.i, p.j - 1) || !L.walkable(p.i, p.j + 1);
  const ahead = path.slice(state.k, state.k + 3), careful = ahead.some((p) => narrow(p) || L.at(p.i, p.j) === 'i' || '<>^v'.includes(L.at(p.i, p.j)));
  const vmax = Math.min(careful ? 4.2 : 7.5, 1.2 + d * 1.4);
  const wx = dx / d * vmax, wz = dz / d * vmax, gain = 0.09;
  return { x: (wx - m.vx) * gain, z: (wz - m.vz) * gain };
}
