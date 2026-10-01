// Level definitions as data. A level is a chain of platforms along -Z; the builder places each from the previous
// one (so the chain is continuous by construction) and `reachable()` proves every jump can be made with the hero's
// real jump numbers, so a level can never ship with an impossible gap.
//
// step: { w, d }      platform size in cells (1 cell = 2 units: x extent 2w, z extent 2d)
//       { gap }       distance between the previous platform's far edge and this one's near edge
//       { dy }        rise (+) or drop (-) of the top surface
//       { dx }        lateral offset of this platform's centre from the previous one
//       { coins }     coins placed on this platform (0-6)
//       { hazard }    'spikes' | 'saw' | 'spikeblock'
//       { moving }    { axis: 'x'|'z'|'y', range, speed } the platform itself moves
//       { spring }    a spring on the platform
//       { checkpoint } a flag that saves progress
//       { goal }      the finish flag
export const HERO = { speed: 5.4, jump: 9.2, gravity: 22, springJump: 15.5, coyote: 0.1, radius: 0.28, height: 0.9, step: 0.32 };

export const LEVELS = [
  { name: 'MEADOW', theme: 'grass', sky: 0x9fd4ff, fog: 0xcfe8ff, par: 55, steps: [
    { w: 2, d: 2 },
    { gap: 1.6, w: 1, d: 1, coins: 2 }, { gap: 2.0, w: 1, d: 1, coins: 2 }, { gap: 2.2, w: 1, d: 1, dy: 0.5, coins: 3 },
    { gap: 1.0, w: 2, d: 2, dy: 0.5, coins: 3, checkpoint: true },
    { gap: 2.4, w: 1, d: 1, dx: 1.5, coins: 2 }, { gap: 2.4, w: 1, d: 1, dx: -3, coins: 2 }, { gap: 2.2, w: 1, d: 2, dx: 1.5, hazard: 'spikes', coins: 3 },
    { gap: 2.0, w: 2, d: 2, coins: 4, spring: true }, { gap: 3.0, w: 1, d: 1, dy: 1, coins: 3 }, { gap: 1.8, w: 2, d: 2, dy: 0.5, goal: true },
  ] },
  { name: 'FROST RIDGE', theme: 'snow', sky: 0xb8d8f5, fog: 0xe3f0fb, par: 75, steps: [
    { w: 2, d: 2 },
    { gap: 2.0, w: 1, d: 1, coins: 2 }, { gap: 2.4, w: 1, d: 1, dy: 1, coins: 2 }, { gap: 2.2, w: 1, d: 1, dy: 0.5, coins: 2 },
    { gap: 1.5, w: 2, d: 2, hazard: 'saw', coins: 3, checkpoint: true },
    { gap: 2.2, w: 1, d: 1, moving: { axis: 'x', range: 2.4, speed: 1.1 }, coins: 2 }, { gap: 1.8, w: 1, d: 2, coins: 2, hazard: 'spikes' },
    { gap: 2.2, w: 1, d: 1, moving: { axis: 'y', range: 1.2, speed: 1.0 }, coins: 2 }, { gap: 2.0, w: 2, d: 2, dy: 0.5, coins: 4, spring: true },
    { gap: 2.8, w: 1, d: 1, dy: 1, hazard: 'spikeblock', coins: 2 }, { gap: 2.2, w: 1, d: 1, dx: 2, coins: 2 }, { gap: 1.6, w: 2, d: 2, goal: true },
  ] },
  { name: 'SKY TOWER', theme: 'grass', sky: 0xffc9a0, fog: 0xffdcc0, par: 95, steps: [
    { w: 2, d: 2 },
    { gap: 2.2, w: 1, d: 1, dy: 1, coins: 2 }, { gap: 2.2, w: 1, d: 1, dy: 1, dx: 2, coins: 2 }, { gap: 2.2, w: 1, d: 1, dy: 1, dx: -2, coins: 2 },
    { gap: 1.4, w: 2, d: 2, dy: 0.5, checkpoint: true, coins: 3, hazard: 'saw' },
    { gap: 2.4, w: 1, d: 1, moving: { axis: 'z', range: 1.8, speed: 1.3 }, coins: 2 }, { gap: 1.8, w: 1, d: 1, dy: 1, spring: true },
    { gap: 3.0, w: 1, d: 1, dy: 1.5, moving: { axis: 'x', range: 2.8, speed: 1.2 }, coins: 3 }, { gap: 1.6, w: 2, d: 2, hazard: 'spikes', coins: 4, checkpoint: true },
    { gap: 2.4, w: 1, d: 1, dy: 1, coins: 2 }, { gap: 2.4, w: 1, d: 1, dy: 1, dx: 2.4, hazard: 'spikeblock', coins: 2 }, { gap: 2.4, w: 1, d: 1, dy: 1, dx: -2.4, coins: 2 },
    { gap: 2.0, w: 3, d: 3, dy: 0.5, goal: true },
  ] },
];

// ── placement ───────────────────────────────────────────────────────────────
export function layout(def) {
  const out = []; let prev = null;
  def.steps.forEach((s, i) => {
    const w = (s.w || 1) * 2, d = (s.d || 1) * 2;      // full extents in units
    let x = 0, z = 0, y = 0;
    if (prev) { x = prev.x + (s.dx || 0); y = prev.y + (s.dy || 0); z = prev.z - prev.d / 2 - (s.gap || 2) - d / 2; }
    const p = { ...s, i, x, y, z, w, d, kind: def.theme };   // w, d are extents in units (the step's w, d are cells)
    out.push(p); prev = p;
  });
  return out;
}

// Can the hero get from platform a to b? Uses the real jump numbers with a safety margin; a moving platform
// widens the effective gap by its travel along the jump axis. Springs lend extra height and range.
export function reachable(a, b, margin = 0.82) {
  const v0 = (a.spring ? HERO.springJump : HERO.jump) * (a.spring ? 1 : 1), g = HERO.gravity;
  const rise = b.y - a.y + (b.moving && b.moving.axis === 'y' ? b.moving.range : 0) * 0.5;
  const disc = v0 * v0 - 2 * g * rise;
  if (disc < 0) return false;                                           // cannot even get that high
  const t = (v0 + Math.sqrt(disc)) / g;                                 // time to come back down to the target's height
  const range = HERO.speed * t * margin;
  // nearest approach between the two top surfaces on the ground plane
  const ax0 = a.x - a.w / 2, ax1 = a.x + a.w / 2, bx0 = b.x - b.w / 2, bx1 = b.x + b.w / 2;
  const az0 = a.z - a.d / 2, bz1 = b.z + b.d / 2;
  const dxGap = Math.max(0, Math.max(ax0, bx0) - Math.min(ax1, bx1));
  const dzGap = Math.max(0, az0 - bz1);
  let dist = Math.hypot(dxGap, dzGap);
  if (b.moving) dist += b.moving.axis === 'y' ? 0 : b.moving.range * 0.6;   // it can be at either end of its path
  if (a.moving) dist += a.moving.axis === 'y' ? 0 : a.moving.range * 0.6;
  return dist <= range;
}

export function unreachable(def) {
  const L = layout(def), bad = [];
  for (let i = 1; i < L.length; i++) if (!reachable(L[i - 1], L[i])) bad.push(i);
  return bad;
}
