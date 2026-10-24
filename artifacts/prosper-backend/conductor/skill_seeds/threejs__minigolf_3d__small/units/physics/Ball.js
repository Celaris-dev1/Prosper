// Ball physics on the XZ plane: rolling friction, walls and posts (circle vs capsule), bumps and humps as slopes,
// the windmill's sweeping blades, and the cup (sink when slow enough, lip out when too fast). Pure maths, fixed step,
// deterministic: the game and the headless solver share it.
import { T, BALL_R, CUP_R } from '../course/Holes.js';

export const PHYS = {
  g: 39,             // gravity in world units/s^2 (a tile is ~1 m drawn 4 units wide)
  roll: 3.4,         // rolling deceleration
  stop: 0.35,        // below this speed on flat ground the ball stops
  bounce: 0.72,      // wall restitution
  maxPower: 19,      // launch speed at full power
  sinkSpeed: 9.5,    // faster than this over the cup lips out
  bumpH: 0.097 * T, bumpR: 0.3 * T, humpH: 0.23 * T, humpW: 0.26 * T,
  bladePeriod: 4.2,  // seconds per windmill turn
};

export function makeBall(x, z) { return { x, z, vx: 0, vz: 0, moving: false, sunk: false, spin: 0, events: [] }; }

export function putt(ball, angle, power) {
  const v = Math.max(0, Math.min(1, power)) * PHYS.maxPower;
  ball.vx = Math.sin(angle) * v; ball.vz = -Math.cos(angle) * v; ball.moving = v > 0; ball.events.push(['putt', power]);
}

// Height of the ground at (x, z) and its slope (dh/dx, dh/dz): bumps are domes, humps a cosine ridge across the lane.
export function ground(hole, x, z) {
  const c = hole.cellAt(x, z); if (!c) return [0, 0, 0];
  if (c.tile === 'bump') {
    const dx = x - c.cx, dz = z - c.cz, d = Math.hypot(dx, dz);
    if (d >= PHYS.bumpR) return [0, 0, 0];
    const k = Math.PI / (2 * PHYS.bumpR), h = PHYS.bumpH * Math.cos(d * k) ** 2, dh = -PHYS.bumpH * Math.sin(2 * d * k) * k;
    return [h, d > 1e-6 ? dh * dx / d : 0, d > 1e-6 ? dh * dz / d : 0];
  }
  if (c.ch === 'h') {
    const s = c.lane === 'z' ? z - c.cz : x - c.cx;
    if (Math.abs(s) >= PHYS.humpW) return [0, 0, 0];
    const k = Math.PI / (2 * PHYS.humpW), h = PHYS.humpH * Math.cos(s * k) ** 2, dh = -PHYS.humpH * Math.sin(2 * s * k) * k;
    return c.lane === 'z' ? [h, 0, dh] : [h, dh, 0];
  }
  return [0, 0, 0];
}

/** Windmill blades: a blade sweeps through the lane for part of each quarter turn; true when the lane is shut. */
export function bladeDown(t, phase = 0) {
  const a = ((t / PHYS.bladePeriod + phase) % 0.25 + 0.25) % 0.25;   // four blades
  return a < 0.075;
}

function capsule(ball, ax, az, bx, bz, r) {
  // push the ball out of a capsule (segment a-b, radius r) and reflect its velocity; returns impact speed
  const abx = bx - ax, abz = bz - az, L2 = abx * abx + abz * abz;
  let t = L2 > 0 ? ((ball.x - ax) * abx + (ball.z - az) * abz) / L2 : 0; t = Math.max(0, Math.min(1, t));
  const px = ax + abx * t, pz = az + abz * t, dx = ball.x - px, dz = ball.z - pz, d = Math.hypot(dx, dz), R = r + BALL_R;
  if (d >= R || d < 1e-9) return 0;
  const nx = dx / d, nz = dz / d, vn = ball.vx * nx + ball.vz * nz;
  ball.x = px + nx * R; ball.z = pz + nz * R;
  if (vn >= 0) return 0;
  ball.vx -= (1 + PHYS.bounce) * vn * nx; ball.vz -= (1 + PHYS.bounce) * vn * nz;
  return -vn;
}

/** Advance the ball by dt seconds. `t` is the course clock (windmills). Events: wall, post, hump, lip, sink, stop. */
export function step(ball, hole, dt, t = 0) {
  if (!ball.moving || ball.sunk) return;
  const sub = 4, h = dt / sub;
  for (let i = 0; i < sub && ball.moving; i++) {
    // slope
    const [, gx, gz] = ground(hole, ball.x, ball.z);
    ball.vx -= PHYS.g * gx * h * 0.7; ball.vz -= PHYS.g * gz * h * 0.7;
    // cup: a gentle pull inside the rim, sink when slow, lip out when fast
    const cdx = hole.cup.x - ball.x, cdz = hole.cup.z - ball.z, cd = Math.hypot(cdx, cdz), sp = Math.hypot(ball.vx, ball.vz);
    if (cd < CUP_R) {
      if (sp < PHYS.sinkSpeed) { ball.sunk = true; ball.moving = false; ball.x = hole.cup.x; ball.z = hole.cup.z; ball.vx = ball.vz = 0; ball.events.push(['sink']); return; }
      if (!ball._lip) { ball._lip = true; ball.events.push(['lip']); const k = 0.55; ball.vx *= k; ball.vz *= k; }
    } else ball._lip = false;
    if (cd < CUP_R + BALL_R * 2 && cd > 1e-6) { ball.vx += cdx / cd * 6 * h; ball.vz += cdz / cd * 6 * h; }
    // rolling friction
    const s = Math.hypot(ball.vx, ball.vz), slope = Math.hypot(gx, gz);
    if (s > 0) { const ns = Math.max(0, s - PHYS.roll * h); ball.vx *= ns / s; ball.vz *= ns / s; }
    ball.x += ball.vx * h; ball.z += ball.vz * h; ball.spin += s * h / BALL_R;
    // walls, posts, windmill
    let hit = 0;
    for (const w of hole.segs) if (Math.abs(ball.x - (w.ax + w.bx) / 2) < T && Math.abs(ball.z - (w.az + w.bz) / 2) < T) hit = Math.max(hit, capsule(ball, w.ax, w.az, w.bx, w.bz, 0));
    if (hit > 0.6) ball.events.push(['wall', hit]);
    for (const p of hole.posts) { const v = capsule(ball, p.x - (p.ax || 0), p.z - (p.az || 0), p.x + (p.ax || 0), p.z + (p.az || 0), p.r); if (v > 0.6) ball.events.push(['post', v]); }
    for (const c of hole.cells) if (c.ch === 'w' && bladeDown(t, c.x * 0.13)) {
      const along = c.lane === 'z' ? [c.cx - T * 0.4, c.cz, c.cx + T * 0.4, c.cz] : [c.cx, c.cz - T * 0.4, c.cx, c.cz + T * 0.4];
      const v = capsule(ball, ...along, 0.05 * T); if (v > 0.3) ball.events.push(['blade', v]);
    }
    // never leave the fairway (a safety net for tunnelling at full power)
    if (!hole.cellAt(ball.x, ball.z)) { ball.x -= ball.vx * h * 1.5; ball.z -= ball.vz * h * 1.5; ball.vx *= -0.5; ball.vz *= -0.5; }
    if (Math.hypot(ball.vx, ball.vz) < PHYS.stop && slope < 0.02) { ball.vx = ball.vz = 0; ball.moving = false; ball.events.push(['stop']); }
  }
}

/** Simulate a putt to rest (or a time cap) without touching the real ball: the solver and the aim preview use this. */
export function simulate(hole, x, z, angle, power, t0 = 0, cap = 14) {
  const b = makeBall(x, z); putt(b, angle, power); let t = t0;
  const dt = 1 / 60; while (b.moving && t - t0 < cap) { step(b, hole, dt, t); t += dt; }
  return { x: b.x, z: b.z, sunk: b.sunk, t: t - t0 };
}
