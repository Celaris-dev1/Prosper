import Phaser from 'phaser';
import { gameConfig, validateConfig } from './config.js';
import BootScene from './scenes/boot.js';
import PreloadScene from './scenes/preload.js';
import MainMenuScene from './scenes/main_menu.js';

class NeonDriftRacer extends Phaser.Game {
  constructor() {
    validateConfig(gameConfig);
    super(gameConfig);

    this.scene.add('boot', BootScene);
    this.scene.add('preload', PreloadScene);
    this.scene.add('main_menu', MainMenuScene);

    this.startGame();
  }

  startGame() {
    if (!this.canvas) {
      throw new Error('Canvas element not found. Check HTML structure.');
    }
    this.scene.start('boot');
  }
}

const checkBrowserSupport = () => {
  if (!window.Phaser) {
    throw new Error('Phaser not loaded. Check CDN or import map.');
  }
  if (!('requestAnimationFrame' in window)) {
    throw new Error('Browser does not support requestAnimationFrame');
  }
  return true;
};

try {
  checkBrowserSupport();
  window.game = new NeonDriftRacer();
} catch (error) {
  console.error('Failed to initialize game:', error.message);
  document.body.innerHTML = `
    <div style="
      color: #ff00ff;
      font-family: Arial, sans-serif;
      display: flex;
      justify-content: center;
      align-items: center;
      height: 100vh;
      text-align: center;
    ">
      <div>
        <h1>Neon Drift Racer</h1>
        <p>Error: ${error.message}</p>
        <p>Please use a modern browser with JavaScript enabled.</p>
      </div>
    </div>
  `;
}