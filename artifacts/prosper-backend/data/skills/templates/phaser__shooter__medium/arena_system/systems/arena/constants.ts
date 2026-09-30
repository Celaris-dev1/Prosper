/**
 * Arena & Camera System — shared constants.
 * All tunables for the bounded top-down arena live here so sibling systems
 * (integration_pass) can import a single source of truth.
 */

export const ARENA = {
  /** World size in pixels (the bounded playfield). */
  WORLD_WIDTH: 2400,
  WORLD_HEIGHT: 1600,
  /** Thickness of the collidable wall ring at the arena edges. */
  WALL_THICKNESS: 64,
  /** Size of one floor tile (background texture is 256x256). */
  TILE_SIZE: 256,
  /** Physics body inset for entities clamped to bounds (half-extent safety). */
  CLAMP_INSET: 24,
} as const;

export const CAMERA = {
  /** Deadzone half-size: camera only recenters when the player leaves it. */
  DEADZONE_WIDTH: 160,
  DEADZONE_HEIGHT: 120,
  /** Lerp factor for smooth follow (0 = snap, 1 = never catch up). */
  FOLLOW_LERP: 0.12,
  /** Camera zoom for the top-down view. */
  ZOOM: 1,
  /** Default shake intensity/duration for big hits. */
  SHAKE_INTENSITY: 0.008,
  SHAKE_DURATION_MS: 180,
} as const;

export const SPAWN = {
  /** Distance from the wall that hive nests sit at. */
  NEST_INSET: 96,
  /** How many spawn points ring the arena. */
  SPAWN_POINT_COUNT: 8,
} as const;

/** Texture keys (loaded by the shared preloader) used by this unit. */
export const ARENA_TEXTURES = {
  FLOOR: 'background',
  FLOOR_ALT: 'background_alt',
  NEST: 'meteor_big',
  STAR: 'star_particle',
} as const;