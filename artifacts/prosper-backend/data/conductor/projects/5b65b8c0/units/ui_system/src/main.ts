import * as Phaser from 'phaser';
import MenuScene from './scenes/MenuScene.js';
import { API_BASE_URL } from './api.js';

// Log API base for debugging
console.log(`API_BASE_URL: ${API_BASE_URL}`);

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#1a1a2e',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [MenuScene],
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  }
};

new Phaser.Game(config);