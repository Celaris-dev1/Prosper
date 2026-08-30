/**
 * Ball physics constants for PongShip.
 * All values are in pixels and seconds (delta is in ms, converted internally).
 */
export const BALL_SIZE = 16;               // diameter in pixels
export const BALL_RADIUS = BALL_SIZE / 2;
export const INITIAL_SPEED = 300;          // pixels per second
export const SPEED_INCREMENT = 20;         // added per paddle hit
export const MAX_SPEED = 800;              // cap to prevent runaway
export const MAX_DELTA_MS = 32;            // clamp delta to avoid tunneling
export const WALL_PADDING = 0;             // extra margin for wall detection

/** Bounds of the playfield (typically the game canvas). */
export interface Bounds {
  top: number;
  bottom: number;
  left: number;
  right: number;
}

/** Ball state used by the physics system. */
export interface BallState {
  x: number;
  y: number;
  vx: number;
  vy: number;
  speed: number;
}