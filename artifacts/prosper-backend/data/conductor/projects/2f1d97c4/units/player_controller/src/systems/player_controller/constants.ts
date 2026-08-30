export const PLAYER = {
  SPRITESHEET_KEY: 'leaf',
  SPRITESHEET_PATH: 'assets/sprites/leaf.png',
  FRAME_WIDTH: 32,
  FRAME_HEIGHT: 32,
  SCALE: 1.5,
  GRAVITY: 1200,
  RUN_SPEED: 200,
  JUMP_FORCE: -500,
  DOUBLE_JUMP_FORCE: -450,
  COYOTE_TIME_MS: 150,
  JUMP_BUFFER_TIME_MS: 100,
  ANIMATIONS: {
    IDLE: 'leaf_idle',
    RUN: 'leaf_run',
    JUMP: 'leaf_jump',
    FALL: 'leaf_fall',
    DOUBLE_JUMP: 'leaf_double_jump'
  }
};

export const INPUT = {
  LEFT: 'left',
  RIGHT: 'right',
  UP: 'up',
  SPACE: 'space'
};

export const PHYSICS = {
  WORLD_BOUNDS: { x: 0, y: 0, width: 800, height: 600 },
  GROUND_CHECK_DISTANCE: 10,
  GROUND_CHECK_RAY_LENGTH: 1
};