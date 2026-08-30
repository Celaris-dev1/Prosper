import { BallState, Bounds, BALL_RADIUS, INITIAL_SPEED, MAX_SPEED, MAX_DELTA_MS } from './constants';

/**
 * Move the ball by its velocity scaled by delta (ms).
 * Clamps delta to prevent tunneling through thin objects.
 * Reflects off top and bottom walls.
 * Returns a new BallState (immutable style).
 */
export function moveBall(ball: BallState, delta: number, bounds: Bounds): BallState {
  const dt = Math.min(delta, MAX_DELTA_MS) / 1000; // seconds
  let { x, y, vx, vy, speed } = ball;

  // Validate inputs
  if (!isFinite(x) || !isFinite(y) || !isFinite(vx) || !isFinite(vy) || !isFinite(speed)) {
    console.warn('BallState contains non-finite values; resetting to center.');
    return resetBall(ball, bounds, 1);
  }

  x += vx * dt;
  y += vy * dt;

  // Top/bottom wall reflection
  if (y - BALL_RADIUS < bounds.top) {
    y = bounds.top + BALL_RADIUS;
    vy = Math.abs(vy);
  } else if (y + BALL_RADIUS > bounds.bottom) {
    y = bounds.bottom - BALL_RADIUS;
    vy = -Math.abs(vy);
  }

  return { x, y, vx, vy, speed };
}

/**
 * Reset the ball to the center of the playfield.
 * Direction: 1 = serve toward right, -1 = toward left.
 * Speed is set to INITIAL_SPEED.
 */
export function resetBall(ball: BallState, bounds: Bounds, direction: 1 | -1 = 1): BallState {
  const angle = (Math.random() * Math.PI / 3) - Math.PI / 6; // -30° to +30°
  const vx = Math.cos(angle) * INITIAL_SPEED * direction;
  const vy = Math.sin(angle) * INITIAL_SPEED;
  return {
    x: (bounds.left + bounds.right) / 2,
    y: (bounds.top + bounds.bottom) / 2,
    vx,
    vy,
    speed: INITIAL_SPEED,
  };
}

/**
 * Increase ball speed after a paddle hit, capped at MAX_SPEED.
 * Returns a new BallState with updated speed and velocity magnitude.
 */
export function increaseSpeed(ball: BallState): BallState {
  const newSpeed = Math.min(ball.speed + 20, MAX_SPEED);
  const currentSpeed = Math.hypot(ball.vx, ball.vy);
  if (currentSpeed === 0) {
    // Degenerate case; reset with direction based on vx sign
    return { ...ball, speed: newSpeed, vx: newSpeed * (ball.vx >= 0 ? 1 : -1), vy: 0 };
  }
  const scale = newSpeed / currentSpeed;
  return {
    ...ball,
    speed: newSpeed,
    vx: ball.vx * scale,
    vy: ball.vy * scale,
  };
}