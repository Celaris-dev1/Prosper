/**
 * Path validation for the Bastion Pass mountain road.
 *
 * Validates that a waypoint list forms a usable, non-self-intersecting path
 * from the enemy spawn to the keep, and enforces a minimum marching distance.
 * Malformed data falls back to the bundled DEFAULT_WAYPOINTS layout.
 */

export interface Waypoint {
  x: number;
  y: number;
}

export interface PathBounds {
  width: number;
  height: number;
}

export interface PathValidationOptions {
  bounds?: PathBounds;
  /** Minimum total marching length the path must exceed (spawn -> keep). */
  minLength?: number;
  /** Minimum straight-line distance spawn -> keep (path must exceed it). */
  minSpawnDistance?: number;
}

export interface PathValidationResult {
  valid: boolean;
  errors: string[];
  pathLength: number;
  spawnDistance: number;
}

/** Result of the tolerant `validatePathData` adapter used by PathFollower. */
export interface PathDataResult {
  waypoints: Waypoint[];
  usedFallback: boolean;
  errors: string[];
  length: number;
}

/** Bundled fallback layout: a winding mountain road (tile coordinates, 64px tiles, 20x13 grid). */
export const DEFAULT_WAYPOINTS: Waypoint[] = [
  { x: -1, y: 2 },
  { x: 4, y: 2 },
  { x: 4, y: 6 },
  { x: 9, y: 6 },
  { x: 9, y: 2 },
  { x: 14, y: 2 },
  { x: 14, y: 10 },
  { x: 6, y: 10 },
  { x: 6, y: 8 },
  { x: 2, y: 8 },
  { x: 2, y: 11 },
];

export const DEFAULT_MIN_LENGTH = 400;
export const DEFAULT_MIN_SPAWN_DISTANCE = 200;

function isFiniteNumber(v: unknown): v is number {
  return typeof v === 'number' && Number.isFinite(v);
}

function isWaypoint(v: unknown): v is Waypoint {
  if (typeof v !== 'object' || v === null) return false;
  const o = v as Record<string, unknown>;
  return isFiniteNumber(o.x) && isFiniteNumber(o.y);
}

/** Total polyline length of a waypoint list. */
export function computePathLength(waypoints: Waypoint[]): number {
  let total = 0;
  for (let i = 1; i < waypoints.length; i++) {
    const dx = waypoints[i].x - waypoints[i - 1].x;
    const dy = waypoints[i].y - waypoints[i - 1].y;
    total += Math.sqrt(dx * dx + dy * dy);
  }
  return total;
}

/** Straight-line distance from the first waypoint to the last (spawn -> keep). */
export function computeSpawnDistance(waypoints: Waypoint[]): number {
  if (waypoints.length < 2) return 0;
  const a = waypoints[0];
  const b = waypoints[waypoints.length - 1];
  return Math.sqrt((b.x - a.x) ** 2 + (b.y - a.y) ** 2);
}

function segmentsIntersect(
  p1: Waypoint, p2: Waypoint,
  p3: Waypoint, p4: Waypoint,
): boolean {
  const d =
    (p2.x - p1.x) * (p4.y - p3.y) - (p2.y - p1.y) * (p4.x - p3.x);
  if (Math.abs(d) < 1e-12) return false;
  const t = ((p3.x - p1.x) * (p4.y - p3.y) - (p3.y - p1.y) * (p4.x - p3.x)) / d;
  const u = ((p3.x - p1.x) * (p2.y - p1.y) - (p3.y - p1.y) * (p2.x - p1.x)) / d;
  return t > 0 && t < 1 && u > 0 && u < 1;
}

function pathSelfIntersects(waypoints: Waypoint[]): boolean {
  for (let i = 1; i < waypoints.length; i++) {
    for (let j = i + 2; j < waypoints.length; j++) {
      if (segmentsIntersect(
        waypoints[i - 1], waypoints[i],
        waypoints[j - 1], waypoints[j],
      )) {
        return true;
      }
    }
  }
  return false;
}

/**
 * Strict validation: returns a report describing whether the waypoint list is
 * a usable spawn-to-keep path. Does NOT fall back.
 */
export function validatePath(
  rawWaypoints: unknown,
  options: PathValidationOptions = {},
): PathValidationResult {
  const errors: string[] = [];
  const minLength = options.minLength ?? DEFAULT_MIN_LENGTH;
  const minSpawnDistance = options.minSpawnDistance ?? DEFAULT_MIN_SPAWN_DISTANCE;

  let waypoints: Waypoint[] = [];
  if (!Array.isArray(rawWaypoints)) {
    errors.push('waypoints must be an array');
  } else {
    const cleaned: Waypoint[] = [];
    for (let i = 0; i < rawWaypoints.length; i++) {
      const w = rawWaypoints[i];
      if (!isWaypoint(w)) {
        errors.push(`waypoint ${i} is malformed (needs finite x/y)`);
        continue;
      }
      cleaned.push({ x: w.x, y: w.y });
    }
    // Drop consecutive duplicates.
    waypoints = cleaned.filter((w, i) =>
      i === 0 || w.x !== cleaned[i - 1].x || w.y !== cleaned[i - 1].y);
  }

  if (waypoints.length < 2) {
    errors.push('path needs at least 2 distinct waypoints');
  }

  const pathLength = waypoints.length >= 2 ? computePathLength(waypoints) : 0;
  const spawnDistance = waypoints.length >= 2 ? computeSpawnDistance(waypoints) : 0;

  if (waypoints.length >= 2 && pathLength <= minLength) {
    errors.push(`path length ${pathLength.toFixed(1)} does not exceed minimum ${minLength}`);
  }
  if (waypoints.length >= 2 && spawnDistance < minSpawnDistance) {
    errors.push(`spawn-to-keep distance ${spawnDistance.toFixed(1)} is below minimum ${minSpawnDistance}`);
  }
  if (waypoints.length >= 2 && pathSelfIntersects(waypoints)) {
    errors.push('path self-intersects');
  }

  if (options.bounds) {
    const { width, height } = options.bounds;
    for (let i = 0; i < waypoints.length; i++) {
      const w = waypoints[i];
      if (w.x < -2 || w.y < -2 || w.x > width + 2 || w.y > height + 2) {
        errors.push(`waypoint ${i} (${w.x},${w.y}) is outside bounds ${width}x${height}`);
        break;
      }
    }
  }

  return {
    valid: errors.length === 0,
    errors,
    pathLength,
    spawnDistance,
  };
}

/**
 * Tolerant validation used by PathFollower: if the raw data fails strict
 * validation, falls back to DEFAULT_WAYPOINTS and reports the errors.
 */
export function validatePathData(
  rawWaypoints: unknown,
  options: PathValidationOptions = {},
): PathDataResult {
  const result = validatePath(rawWaypoints, options);
  if (result.valid && Array.isArray(rawWaypoints)) {
    const cleaned: Waypoint[] = [];
    for (const w of rawWaypoints as unknown[]) {
      if (isWaypoint(w)) cleaned.push({ x: w.x, y: w.y });
    }
    const deduped = cleaned.filter((w, i) =>
      i === 0 || w.x !== cleaned[i - 1].x || w.y !== cleaned[i - 1].y);
    return {
      waypoints: deduped,
      usedFallback: false,
      errors: [],
      length: computePathLength(deduped),
    };
  }
  return {
    waypoints: DEFAULT_WAYPOINTS.map((w) => ({ ...w })),
    usedFallback: true,
    errors: result.errors,
    length: computePathLength(DEFAULT_WAYPOINTS),
  };
}

/** Minimum distance from a point to the path polyline. */
export function distanceToPath(x: number, y: number, path: Waypoint[]): number {
  let best = Infinity;
  for (let i = 1; i < path.length; i++) {
    const a = path[i - 1];
    const b = path[i];
    const dx = b.x - a.x;
    const dy = b.y - a.y;
    const lenSq = dx * dx + dy * dy;
    let t = 0;
    if (lenSq > 0) {
      t = ((x - a.x) * dx + (y - a.y) * dy) / lenSq;
      t = Math.max(0, Math.min(1, t));
    }
    const px = a.x + dx * t;
    const py = a.y + dy * t;
    const dist = Math.hypot(x - px, y - py);
    if (dist < best) best = dist;
  }
  return path.length < 2 ? Infinity : best;
}