export const GAME_WIDTH = 800;
export const GAME_HEIGHT = 600;
export const PADDLE_SPEED = 400;
export const BALL_SPEED = 300;
export const BRICK_ROWS = 5;
export const BRICK_COLS = 10;
export const BRICK_GAP = 4;
export const BRICK_HEIGHT = 20;
export const BRICK_TOP_OFFSET = 60;

export const gameConfig: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: GAME_WIDTH,
  height: GAME_HEIGHT,
  backgroundColor: '#1a1a2e',
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scene: []
};