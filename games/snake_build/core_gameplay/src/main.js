import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene.js';
import { BOARD_WIDTH, BOARD_HEIGHT } from './config.js';

const config = {
  type: Phaser.AUTO,
  width: BOARD_WIDTH,
  height: BOARD_HEIGHT,
  backgroundColor: '#0f0f23',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
  scene: [GameScene],
};

new Phaser.Game(config);