import Phaser from 'phaser';

export const GAME_WIDTH = 1280;
export const GAME_HEIGHT = 720;
export const SCALE_MODE = Phaser.Scale.FIT;
export const ZOOM_FACTOR = 1;

export const gameConfig = {
  type: Phaser.AUTO,
  width: GAME_WIDTH,
  height: GAME_HEIGHT,
  scale: {
    mode: SCALE_MODE,
    autoCenter: Phaser.Scale.CENTER_BOTH,
    parent: 'game-container',
  },
  scene: ['boot', 'preload', 'main_menu'],
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false,
    },
  },
  render: {
    antialias: true,
    pixelArt: false,
  },
  input: {
    activePointers: 2,
  },
  backgroundColor: '#0a0a1a',
};

export function validateConfig(config) {
  if (!config) throw new Error('Game config is undefined');
  if (typeof config.width !== 'number' || config.width <= 0) {
    throw new Error('Invalid game width');
  }
  if (typeof config.height !== 'number' || config.height <= 0) {
    throw new Error('Invalid game height');
  }
  if (!Array.isArray(config.scene)) {
    throw new Error('Scenes must be an array');
  }
  return true;
}