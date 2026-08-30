/**
 * Ball Physics System - public API.
 * Handles movement, wall bounces, paddle collisions, and reset.
 */
export { BALL_SIZE, BALL_RADIUS, INITIAL_SPEED, SPEED_INCREMENT, MAX_SPEED, MAX_DELTA_MS } from './constants';
export type { Bounds, BallState } from './constants';
export { moveBall, resetBall, increaseSpeed } from './physics';
export { aabbCollision, checkPaddleCollision } from './collision';
export type { PaddleRect } from './collision';