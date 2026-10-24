// RUSH HOUR: the run itself, as pure logic. Three lanes, the runner switches lanes, jumps and slides; the street ahead
// is generated row by row from a seed so a run can be replayed and the generator tested headless. Every row leaves at
// least one way through (a free lane, a jump or a slide) that a runner can reach from where the last row left them.
//
// Distances are world units along the street (s grows ahead of the runner); 1 unit is about half a metre.

export const LANE_W = 2.6;
export const LANES = [-1, 0, 1];
export const laneX = (l) => l * LANE_W;
export const RUN = {
  jumpV: 13.5, gravity: 38, slideTime: 0.62, switchTime: 0.16, stand: 1.9, crouch: 0.85,
  startSpeed: 16, maxSpeed: 34, accel: 0.22,     // speed grows by `accel` per second of running
  reach: 0.7,                                    // half-depth of the runner along the street
};
// obstacle kinds: height band [bottom, top] and half-length along the street
export const KIND = {
  car:  { band: [0, 3], half: 2.2, how: 'dodge' },
  bus:  { band: [0, 4], half: 3.2, how: 'dodge' },
  low:  { band: [0, 1.0], half: 0.45, how: 'jump' },
  high: { band: [1.25, 4], half: 0.4, how: 'slide' },
};

export function rng(seed) { let s = seed >>> 0; return () => { s = (s + 0x6d2b79f5) >>> 0; let t = s; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/** The street generator. next(speed) returns the next row: { s, items: [{lane, kind, s, v}], coins: [{lane, s, y}] }. */
export class Street {
  constructor(seed = 1, { density = 1 } = {}) { this.r = rng(seed); this.s = 40; this.free = 0; this.density = density; this.rows = 0; }
  next(speed) {
    const r = this.r, gap = Math.max(16, speed * 1.05) / Math.min(1.3, this.density) + r() * 6;
    this.s += gap; const s = this.s, row = { s, items: [], coins: [] }; this.rows++;
    const pickLane = (not) => { const opts = LANES.filter((l) => !not.includes(l)); return opts[Math.floor(r() * opts.length)]; };
    const t = r(), d = Math.min(1, 0.35 + this.rows * 0.012) * this.density;    // later rows are busier
    if (this.rows < 3 || t < 0.18) {                   // a breather: one obstacle, a coin line beside it
      const l = pickLane([]), kind = r() < 0.5 ? 'low' : r() < 0.5 ? 'high' : 'car';
      row.items.push({ lane: l, kind, s });
      const cl = pickLane([l]); for (let i = 0; i < 6; i++) row.coins.push({ lane: cl, s: s - 6 + i * 2.4, y: 1 });
      this.free = cl;
    } else if (t < 0.18 + 0.4 * d) {                   // traffic: two lanes blocked by vehicles, one open next to the last free lane
      const free = clampLane(this.free + (r() < 0.5 ? -1 : 1) * (r() < 0.6 ? 1 : 0));
      for (const l of LANES) if (l !== free) row.items.push({ lane: l, kind: r() < 0.25 ? 'bus' : 'car', s: s + (r() - 0.5) * 3, v: r() < 0.35 ? 4 + r() * 4 : 0 });
      for (let i = 0; i < 5; i++) row.coins.push({ lane: free, s: s - 5 + i * 2.5, y: 1 });
      this.free = free;
    } else if (t < 0.8) {                               // a barrier line across the street: jump the low ones, slide the high ones
      const kinds = LANES.map(() => (r() < 0.5 ? 'low' : 'high'));
      if (r() < 0.4) kinds[LANES.indexOf(pickLane([]))] = 'car';
      LANES.forEach((l, i) => row.items.push({ lane: l, kind: kinds[i], s }));
      const li = kinds.findIndex((k) => k !== 'car'); this.free = LANES[li];
      if (kinds[li] === 'low') for (let i = 0; i < 5; i++) row.coins.push({ lane: LANES[li], s: s - 4 + i * 2, y: 1 + Math.sin(i / 4 * Math.PI) * 3 });   // an arc over the jump
    } else {                                            // a coin run with a single car to steer round
      const l = pickLane([]); row.items.push({ lane: l, kind: 'car', s, v: r() < 0.5 ? 6 : 0 });
      const cl = pickLane([l]); for (let i = 0; i < 10; i++) row.coins.push({ lane: cl, s: s - 10 + i * 2.2, y: 1 });
      this.free = cl;
    }
    return row;
  }
}
const clampLane = (l) => Math.max(-1, Math.min(1, l));

/** The runner: lane position, jump height and slide timer, advanced by actions. */
export class Runner {
  constructor() { this.reset(); }
  reset() { Object.assign(this, { lane: 0, x: 0, y: 0, vy: 0, slide: 0, s: 0, speed: RUN.startSpeed, dead: false, coins: 0, events: [], t: 0 }); }
  height() { return this.slide > 0 ? RUN.crouch : RUN.stand; }
  act({ left, right, jump, slide }) {
    if (this.dead) return;
    if (left && this.lane > -1) { this.lane--; this.events.push(['lane', -1]); }
    if (right && this.lane < 1) { this.lane++; this.events.push(['lane', 1]); }
    if (jump && this.y <= 0.001) { this.vy = RUN.jumpV; this.slide = 0; this.events.push(['jump']); }
    if (slide) { if (this.y > 0.001) this.vy = Math.min(this.vy, -RUN.jumpV); this.slide = RUN.slideTime; this.events.push(['slide']); }   // slide in the air slams down
  }
  update(dt, maxSpeed = RUN.maxSpeed, accel = RUN.accel) {
    if (this.dead) return;
    this.t += dt; this.speed = Math.min(maxSpeed, this.speed + accel * dt); this.s += this.speed * dt;
    const tx = laneX(this.lane); this.x += (tx - this.x) * Math.min(1, dt / RUN.switchTime * 2.2);
    if (this.y > 0 || this.vy > 0) { this.vy -= RUN.gravity * dt; this.y = Math.max(0, this.y + this.vy * dt); if (this.y === 0) { this.vy = 0; this.events.push(['land']); } }
    if (this.slide > 0) this.slide = Math.max(0, this.slide - dt);
  }
  /** Does this obstacle touch the runner now? */
  hits(o) {
    const k = KIND[o.kind];
    if (Math.abs(o.s - this.s) > k.half + RUN.reach) return false;
    if (Math.abs(laneX(o.lane) - this.x) > LANE_W * 0.55) return false;
    const bottom = this.y, top = this.y + this.height();
    return top > k.band[0] && bottom < k.band[1];
  }
}

/** One fixed step of a whole run: move vehicles, advance the runner, collect coins, detect a crash. */
export function stepRun(run, rows, dt) {
  const me = run.runner; me.update(dt, run.maxSpeed, run.accel);
  for (const row of rows) {
    // moving vehicles drive toward the runner at speed v and are timed to sit at their row exactly as the runner gets
    // there, so they never drift back into the row before (which would close the way through it)
    for (const o of row.items) { if (o.v) { if (o.s0 === undefined) o.s0 = o.s; o.s = o.s0 + o.v * (o.s0 - me.s) / me.speed; } if (!o.passed && me.hits(o)) { me.dead = true; me.events.push(['crash', o.kind]); return; } if (o.s < me.s - 4) o.passed = true; }
    for (const c of row.coins) if (!c.got && Math.abs(c.s - me.s) < 1.1 && Math.abs(laneX(c.lane) - me.x) < 1.1 && Math.abs(c.y - (me.y + 1)) < 1.4) { c.got = true; me.coins++; me.events.push(['coin']); }
  }
}

/** What a careful runner would do about the next rows: used by the test bot and the attract-mode demo. */
export function botActions(me, rows) {
  const ahead = rows.flatMap((r) => r.items).filter((o) => o.s + KIND[o.kind].half > me.s - 0.5 && o.s - me.s < me.speed * 0.9 + 6).sort((a, b) => a.s - b.s);
  const act = { left: false, right: false, jump: false, slide: false };
  if (!ahead.length) return act;
  const first = ahead[0].s, row = ahead.filter((o) => o.s < first + 6);
  const blockedBy = (l) => row.find((o) => o.lane === l);
  const cost = (l) => { const o = blockedBy(l); return !o ? 0 : o.kind === 'low' || o.kind === 'high' ? 1 : 9; };
  const best = [...LANES].sort((a, b) => cost(a) + Math.abs(a - me.lane) * 0.3 - (cost(b) + Math.abs(b - me.lane) * 0.3))[0];
  if (best < me.lane) act.left = true; else if (best > me.lane) act.right = true;
  const o = blockedBy(me.lane), dist = o ? o.s - KIND[o.kind].half - me.s : 99;
  if (o && o.kind === 'low' && dist < me.speed * 0.28 + 1 && dist > 0) act.jump = true;
  if (o && o.kind === 'high' && dist < me.speed * 0.2 + 1.5 && dist > -0.5 && me.slide < 0.1) act.slide = true;
  return act;
}
