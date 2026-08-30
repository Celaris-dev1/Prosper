// Boot file for Mini Paddle Bounce v2.
// Written as a plain ES module (no TS-only syntax) so it runs in a browser
// without a bundler; the .ts extension is kept per project convention.
import Phaser from 'phaser';
import GameScene from './scenes/GameScene.ts';

// API base URL is set by index.html before this module loads; keep a safe default.
window.API_BASE_URL = window.API_BASE_URL || 'http://localhost:8000';

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#1a1a2e',
  parent: 'game-container',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scene: [GameScene]
};

// eslint-disable-next-line no-new
new Phaser.Game(config);