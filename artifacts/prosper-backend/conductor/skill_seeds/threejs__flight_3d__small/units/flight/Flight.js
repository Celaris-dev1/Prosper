// SKY RINGS: arcade flying as pure logic. An island archipelago defined by a height function, ring courses threaded
// between and over the islands, an arcade flight model (bank to turn, dive to gain speed, climb to lose it), ring
// passes and misses, crashes into terrain or sea, and an autopilot that flies any course (bot, attract mode, and the
// par times for medals). Units are metres and seconds; +y is up and a yaw of 0 flies toward +z.

export const FLY = {
  minSpeed: 22, maxSpeed: 58, boostSpeed: 85, accel: 14, gravity: 9,
  rollRate: 2.8, pitchRate: 1.15, turnRate: 1.3, autoLevel: 1.6, maxRoll: 1.25, maxPitch: 1.2,
  ringR: 9, ceiling: 340, bound: 720, groundClear: 1.6, boostTime: 2.2,
};

export const ISLANDS = [
  { x: 0, z: 140, r: 150, h: 55 }, { x: -270, z: -90, r: 130, h: 120 }, { x: 250, z: -170, r: 170, h: 165 },
  { x: 130, z: 360, r: 95, h: 40 }, { x: -230, z: 300, r: 120, h: 85 }, { x: 420, z: 200, r: 90, h: 60 }, { x: -470, z: 120, r: 85, h: 70 },
];

function hash(i, j) { let h = (i * 374761393 + j * 668265263) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function vnoise(x, z) {
  const i = Math.floor(x), j = Math.floor(z), fx = x - i, fz = z - j, u = fx * fx * (3 - 2 * fx), v = fz * fz * (3 - 2 * fz);
  const a = hash(i, j), b = hash(i + 1, j), c = hash(i, j + 1), d = hash(i + 1, j + 1);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
/** Terrain height at (x, z); the sea is y = 0, so negative values are underwater. */
export function height(x, z) {
  let h = -14;
  for (const s of ISLANDS) {
    const d = Math.hypot(x - s.x, z - s.z) / s.r; if (d >= 1.25) continue;
    const f = Math.max(0, 1 - d), ridge = 1 - Math.abs(vnoise(x / 60 + s.x, z / 60) * 2 - 1);
    h = Math.max(h, -14 + (s.h + 14) * f * f * (0.75 + 0.5 * ridge) + vnoise(x / 18, z / 18) * 4 * f);
  }
  return h;
}

/** Three courses; each ring is [x, z, altitude]. A ring never sits closer than 14 m to the ground below it. */
export const COURSES = [
  { name: 'Lagoon Loop', rings: [[0, -40, 30], [-110, 30, 34], [-150, 190, 40], [-60, 330, 34], [100, 280, 38], [210, 150, 36], [170, 10, 52], [60, -90, 34], [-40, -150, 28], [0, -40, 30]] },
  { name: 'Outer Isles', rings: [[-80, -260, 40], [-160, -200, 60], [-270, -230, 85], [-380, -120, 70], [-360, 40, 55], [-260, 140, 50], [-120, 230, 42], [10, 260, 36], [150, 230, 40], [330, 160, 55], [380, 20, 75], [440, -120, 70], [420, -330, 70], [160, -410, 60], [20, -300, 50]] },
  { name: 'Summit Climb', rings: [[-120, -340, 60], [80, -330, 110], [230, -300, 170], [330, -190, 210], [250, -60, 220], [120, -150, 200], [-60, -40, 170], [-230, -60, 160], [-300, -190, 140], [-160, -300, 100], [40, -220, 80], [80, -40, 70]] },
];

export function ringsOf(course, o = FLY) {
  const pts = course.rings.map(([x, z, a]) => ({ x, z, y: Math.max(a, height(x, z) + 14) }));
  return pts.map((p, i) => {
    const prev = pts[Math.max(0, i - 1)], next = pts[Math.min(pts.length - 1, i + 1)];
    let nx = next.x - prev.x, ny = (next.y - prev.y) * 0.5, nz = next.z - prev.z; if (i === 0) { nx = next.x - p.x; ny = 0; nz = next.z - p.z; }
    const l = Math.hypot(nx, ny, nz) || 1;
    return { i, x: p.x, y: p.y, z: p.z, nx: nx / l, ny: ny / l, nz: nz / l, r: o.ringR, boost: i > 0 && i % 4 === 0, passed: false };
  });
}

export function forward(yaw, pitch) { return { x: Math.sin(yaw) * Math.cos(pitch), y: Math.sin(pitch), z: Math.cos(yaw) * Math.cos(pitch) }; }
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));

export class Flight {
  constructor(course, o = FLY) {
    this.o = { ...FLY, ...o }; this.course = course; this.rings = ringsOf(course, this.o); this.next = 0; this.t = 0; this.events = [];
    const a = this.rings[0], b = this.rings[1];
    // start 160 m behind the first ring, lined up with it
    const dx = a.nx, dz = a.nz, l = Math.hypot(dx, dz) || 1;
    this.p = { x: a.x - dx / l * 160, y: a.y + 4, z: a.z - dz / l * 160 }; this.yaw = Math.atan2(dx, dz); this.pitch = 0; this.roll = 0;
    if (height(this.p.x, this.p.z) + 10 > this.p.y) this.p.y = height(this.p.x, this.p.z) + 20;
    this.speed = (this.o.minSpeed + this.o.maxSpeed) / 2; this.throttle = 0.7; this.boost = 0; this.crashed = false; this.finished = false; this.misses = 0; this._side = this._sideOf(a);
    this.input = { pitch: 0, roll: 0, throttle: 0, boost: false }; void b;
  }
  _sideOf(r) { return (this.p.x - r.x) * r.nx + (this.p.y - r.y) * r.ny + (this.p.z - r.z) * r.nz; }
  get target() { return this.rings[this.next]; }
  step(dt) {
    if (this.crashed || this.finished) return;
    const o = this.o, I = this.input; this.t += dt;
    // bank: roll toward the stick, and level out by itself when the stick is centred
    if (Math.abs(I.roll) > 0.05) this.roll += I.roll * o.rollRate * dt; else this.roll -= this.roll * Math.min(1, o.autoLevel * dt);
    this.roll = clamp(this.roll, -o.maxRoll, o.maxRoll);
    this.pitch = clamp(this.pitch + I.pitch * o.pitchRate * dt * (1 - Math.abs(Math.sin(this.roll)) * 0.3), -o.maxPitch, o.maxPitch);
    // banking turns the plane; a hard bank also bleeds a little speed
    const spd = this.speed / o.maxSpeed;
    this.yaw = wrap(this.yaw - Math.sin(this.roll) * o.turnRate * dt * (0.7 + 0.3 * spd));
    this.throttle = clamp(this.throttle + I.throttle * dt * 0.8, 0, 1);
    if (this.boost > 0) this.boost -= dt;
    const want = this.boost > 0 ? o.boostSpeed : o.minSpeed + this.throttle * (o.maxSpeed - o.minSpeed);
    this.speed += clamp(want - this.speed, -o.accel * dt, o.accel * dt) - Math.sin(this.pitch) * o.gravity * dt - Math.abs(Math.sin(this.roll)) * 1.2 * dt;
    this.speed = clamp(this.speed, o.minSpeed * 0.8, o.boostSpeed);
    // the sky has a lid and the map has edges: both gently push you back
    if (this.p.y > o.ceiling) this.pitch = Math.min(this.pitch, -0.2);
    const r = Math.hypot(this.p.x, this.p.z);
    if (r > o.bound) { const home = Math.atan2(-this.p.x, -this.p.z); this.yaw = wrap(this.yaw + clamp(wrap(home - this.yaw), -1, 1) * dt * 1.2); if (!this._warned) { this.events.push(['bounds']); this._warned = true; } } else this._warned = false;
    const f = forward(this.yaw, this.pitch);
    this.p.x += f.x * this.speed * dt; this.p.y += f.y * this.speed * dt; this.p.z += f.z * this.speed * dt;
    const g = Math.max(0, height(this.p.x, this.p.z));
    if (this.p.y < g + o.groundClear) { this.crashed = true; this.events.push(['crash', g > 0.5 ? 'ground' : 'sea']); return; }
    // ring crossing: the plane goes from behind the ring's plane to in front of it
    const ring = this.target, side = this._sideOf(ring);
    if (this._side < 0 && side >= 0) {
      const lx = this.p.x - ring.x, ly = this.p.y - ring.y, lz = this.p.z - ring.z, along = lx * ring.nx + ly * ring.ny + lz * ring.nz;
      const off = Math.hypot(lx - along * ring.nx, ly - along * ring.ny, lz - along * ring.nz);
      if (off <= ring.r) {
        ring.passed = true; this.events.push(['ring', ring.i, off]);
        if (ring.boost) { this.boost = o.boostTime; this.events.push(['boost']); }
        this.next++;
        if (this.next >= this.rings.length) { this.finished = true; this.events.push(['finish', this.t]); return; }
        this._side = this._sideOf(this.target); return;
      }
      if (off < ring.r * 4) { this.misses++; this.events.push(['miss', ring.i]); }
    }
    this._side = side;
  }
}

/** Autopilot: bank toward the next ring, pitch to its height, climb over terrain ahead. Fills flight.input. */
export function autopilot(fl, { wobble = 0, r = Math.random } = {}) {
  const ring = fl.target; if (!ring) return;
  // aim at a point just before the ring along its axis so the approach lines up with it
  const d0 = Math.hypot(ring.x - fl.p.x, ring.z - fl.p.z), lead = d0 < 60 ? 0 : Math.min(40, d0 * 0.35);
  const tx = ring.x - ring.nx * lead + (r() - 0.5) * wobble, ty = ring.y - ring.ny * lead, tz = ring.z - ring.nz * lead + (r() - 0.5) * wobble;
  const dx = tx - fl.p.x, dy = ty - fl.p.y, dz = tz - fl.p.z, dh = Math.hypot(dx, dz);
  const yawErr = wrap(Math.atan2(dx, dz) - fl.yaw);
  // a ring inside the turning circle cannot be reached by turning harder: fly straight to open the distance first
  const turnR = fl.speed / (fl.o.turnRate * Math.sin(1.1)), dRing = Math.hypot(ring.x - fl.p.x, ring.z - fl.p.z);
  if (fl._extend > 0) fl._extend -= 1 / 30; else if (dRing < turnR * 1.3 && Math.abs(yawErr) > 1.4) fl._extend = 1.6;
  const rollTarget = fl._extend > 0 ? 0 : clamp(-yawErr * 2.4, -1.1, 1.1);
  fl.input.roll = clamp((rollTarget - fl.roll) * 3, -1, 1);
  let pitchTarget = clamp(Math.atan2(dy, dh), -0.6, 0.6);
  const f = forward(fl.yaw, 0);
  for (const look of [25, 60, 110]) { const ax = fl.p.x + f.x * look, az = fl.p.z + f.z * look; if (height(ax, az) + 18 > fl.p.y) pitchTarget = Math.max(pitchTarget, 0.45); }
  fl.input.pitch = clamp((pitchTarget - fl.pitch) * 3, -1, 1);
  fl.input.throttle = Math.abs(yawErr) > 0.7 && dRing < turnR * 3 ? -1 : 1;
}

/** Fly a course with the autopilot at a fixed step; returns time and outcome (used for medal par times and tests). */
export function flyBot(course, { dt = 1 / 30, limit = 400, wobble = 0, r = Math.random, o } = {}) {
  const fl = new Flight(course, o);
  while (!fl.crashed && !fl.finished && fl.t < limit) { autopilot(fl, { wobble, r }); fl.step(dt); }
  return { time: fl.t, finished: fl.finished, crashed: fl.crashed, rings: fl.next, total: fl.rings.length, misses: fl.misses };
}
