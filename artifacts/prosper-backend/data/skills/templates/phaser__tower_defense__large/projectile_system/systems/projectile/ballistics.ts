/**
 * Ballistics helpers: steering, lead prediction, and travel-time estimation
 * shared by the projectile classes.
 */

import type { ProjectileTarget } from './Projectile';

export interface Vec2 {
  x: number;
  y: number;
}

export function distance(ax: number, ay: number, bx: number, by: number): number {
  return Math.hypot(bx - ax, by - ay);
}

/** Predict where a target will be after `ms` milliseconds, given its velocity. */
export function predictPosition(
  target: ProjectileTarget,
  velocity: Vec2,
  ms: number
): Vec2 {
  const t = Math.max(0, ms) / 1000;
  return {
    x: target.x + (velocity.x || 0) * t,
    y: target.y + (velocity.y || 0) * t,
  };
}

/** Iterative lead: solve travel time so a projectile of `speed` intercepts. */
export function leadTarget(
  target: ProjectileTarget,
  velocity: Vec2,
  fromX: number,
  fromY: number,
  speed: number,
  iterations = 3
): Vec2 {
  let px = target.x;
  let py = target.y;
  if (!Number.isFinite(speed) || speed <= 0) return { x: px, y: py };
  for (let i = 0; i < Math.max(1, Math.min(iterations, 8)); i++) {
    const travelMs = (distance(fromX, fromY, px, py) / speed) * 1000;
    const p = predictPosition(target, velocity, travelMs);
    px = p.x;
    py = p.y;
  }
  return { x: px, y: py };
}

/** Steering vector toward a point at a given speed (normalized * speed). */
export function steerToward(
  fromX: number,
  fromY: number,
  toX: number,
  toY: number,
  speed: number
): Vec2 {
  const dx = toX - fromX;
  const dy = toY - fromY;
  const len = Math.hypot(dx, dy);
  if (len < 1e-6 || !Number.isFinite(speed) || speed <= 0) return { x: 0, y: 0 };
  return { x: (dx / len) * speed, y: (dy / len) * speed };
}

/** Angle (radians) of a velocity vector, 0 when degenerate. */
export function angleOf(vx: number, vy: number): number {
  if (!Number.isFinite(vx) || !Number.isFinite(vy)) return 0;
  if (vx === 0 && vy === 0) return 0;
  return Math.atan2(vy, vx);
}

/** True when the projectile is within `radius` of the target's centre. */
export function withinHitRadius(
  px: number,
  py: number,
  target: ProjectileTarget,
  radius: number
): boolean {
  if (!Number.isFinite(radius) || radius <= 0) return false;
  return distance(px, py, target.x, target.y) <= radius;
}