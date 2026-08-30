import { BallState, Bounds, BALL_RADIUS, PADDLE_WIDTH, PADDLE_HEIGHT } from './constants';
import { increaseSpeed } from './physics';

/** Rectangle for a paddle. */
export interface PaddleRect {
  x: number; // left edge
  y: number; // top edge
  width: number;
  height: number;
}

/**
 * AABB collision test between ball (circle approximated as square) and a paddle.
 * Returns true if they overlap.
 */
export function aabbCollision(ball: BallState, paddle: PaddleRect): boolean {
  const ballLeft = ball.x - BALL_RADIUS;
  const ballRight = ball.x + BALL_RADIUS;
  const ballTop = ball.y - BALL_RADIUS;
  const ballBottom = ball.y + BALL_RADIUS;

  return (
    ballLeft < paddle.x + paddle.width &&
    ballRight > paddle.x &&
    ballTop < paddle.y + paddle.height &&
    ballBottom > paddle.y
  );
}

/**
 * Check collision with left and right paddles.
 * If a collision occurs, reflect the ball's x velocity, increase speed,
 * and adjust the y velocity based on where the ball hit the paddle.
 * Returns a new BallState (or the original if no collision).
 */
export function checkPaddleCollision(
  ball: BallState,
  leftPaddle: PaddleRect,
  rightPaddle: PaddleRect
): BallState {
  let newBall = ball;

  if (ball.vx < 0 && aabbCollision(ball, leftPaddle)) {
    newBall = reflectPaddleHit(ball, leftPaddle, 1);
  } else if (ball.vx > 0 && aabbCollision(ball, rightPaddle)) {
    newBall = reflectPaddleHit(ball, rightPaddle, -1);
  }

  return newBall;
}

/**
 * Reflect ball off a paddle and adjust angle based on hit position.
 * direction: 1 = ball moves right, -1 = ball moves left (after reflection).
 */
function reflectPaddleHit(ball: BallState, paddle: PaddleRect, direction: 1 | -1): BallState {
  // Relative hit position: -1 (top) to +1 (bottom)
  const hitPos = (ball.y - paddle.y) / paddle.height * 2 - 1;
  const maxAngle = Math.PI / 3; // 60°
  const angle = hitPos * maxAngle;

  // New velocity direction
  const vx = Math.cos(angle) * ball.speed * direction;
  const vy = Math.sin(angle) * ball.speed;

  // Ensure ball is just outside the paddle to prevent sticking
  const newX = direction > 0
    ? paddle.x + paddle.width + BALL_RADIUS
    : paddle.x - BALL_RADIUS;

  return {
    ...ball,
    x: newX,
    vx,
    vy,
  };
}