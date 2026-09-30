export interface Waypoint {
  readonly x: number;
  readonly y: number;
}

export const TILE_SIZE = 64;

export const WORLD_WIDTH = 1280;
export const WORLD_HEIGHT = 720;

export const PATH_TEXTURE_KEY = 'tile_dirt_path';
export const BUILD_PAD_TEXTURE_KEY = 'tile_build_pad';
export const KEEP_TEXTURE_KEY = 'hint_keep_sprite';

export const PATH_WAYPOINTS: readonly Waypoint[] = [
  { x: -32, y: 128 },
  { x: 256, y: 128 },
  { x: 256, y: 320 },
  { x: 96, y: 320 },
  { x: 96, y: 544 },
  { x: 512, y: 544 },
  { x: 512, y: 224 },
  { x: 768, y: 224 },
  { x: 768, y: 608 },
  { x: 1056, y: 608 },
  { x: 1056, y: 352 },
  { x: 1312, y: 352 },
];

export const KEEP_POSITION: Waypoint = { x: 1248, y: 352 };

export const BUILD_SPOTS: readonly Waypoint[] = [
  { x: 160, y: 224 },
  { x: 352, y: 224 },
  { x: 352, y: 448 },
  { x: 224, y: 448 },
  { x: 224, y: 640 },
  { x: 416, y: 640 },
  { x: 608, y: 448 },
  { x: 608, y: 128 },
  { x: 864, y: 320 },
  { x: 864, y: 704 },
  { x: 1152, y: 512 },
  { x: 960, y: 256 },
];

function assert(cond: boolean, msg: string): void {
  if (!cond) throw new Error(`[path] Invalid path data: ${msg}`);
}

export function validatePath(): void {
  assert(PATH_WAYPOINTS.length >= 2, 'path must have at least 2 waypoints');
  for (let i = 0; i < PATH_WAYPOINTS.length; i++) {
    const wp = PATH_WAYPOINTS[i];
    assert(Number.isFinite(wp.x) && Number.isFinite(wp.y), `waypoint ${i} must have finite coordinates`);
    if (i > 0) {
      const prev = PATH_WAYPOINTS[i - 1];
      const moved = wp.x !== prev.x || wp.y !== prev.y;
      assert(moved, `waypoint ${i} duplicates waypoint ${i - 1}`);
    }
  }
  for (let i = 0; i < BUILD_SPOTS.length; i++) {
    const spot = BUILD_SPOTS[i];
    assert(Number.isFinite(spot.x) && Number.isFinite(spot.y), `build spot ${i} must have finite coordinates`);
    assert(spot.x >= 0 && spot.x <= WORLD_WIDTH, `build spot ${i} x out of world bounds`);
    assert(spot.y >= 0 && spot.y <= WORLD_HEIGHT, `build spot ${i} y out of world bounds`);
  }
  assert(Number.isFinite(KEEP_POSITION.x) && Number.isFinite(KEEP_POSITION.y), 'keep position must be finite');
  assert(TILE_SIZE > 0, 'TILE_SIZE must be > 0');
}

export function pathLength(): number {
  let total = 0;
  for (let i = 1; i < PATH_WAYPOINTS.length; i++) {
    const a = PATH_WAYPOINTS[i - 1];
    const b = PATH_WAYPOINTS[i];
    total += Math.hypot(b.x - a.x, b.y - a.y);
  }
  return total;
}

validatePath();