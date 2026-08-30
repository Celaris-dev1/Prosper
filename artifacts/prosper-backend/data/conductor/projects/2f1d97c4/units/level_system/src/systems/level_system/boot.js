import Phaser from 'phaser';
import { LevelLoader } from './LevelLoader.js';

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  scene: [LevelLoader],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 800 },
      debug: false
    }
  }
};

const game = new Phaser.Game(config);
window.game = game;