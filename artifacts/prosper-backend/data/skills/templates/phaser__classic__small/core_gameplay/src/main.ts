import Phaser from 'phaser';
import { GameScene } from './scenes/GameScene.js';

const BOARD_PIXELS = 640;

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: BOARD_PIXELS,
  height: BOARD_PIXELS,
  backgroundColor: '#1a1a2e',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
  scene: [GameScene],
};

new Phaser.Game(config);