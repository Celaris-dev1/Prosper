import Phaser from 'phaser';
import { GameUI } from './GameUI.js';

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#111111',
  parent: 'game-container',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [GameUI],
  physics: {
    default: 'arcade',
    arcade: {
      debug: false
    }
  }
};

window.addEventListener('load', () => {
  // Create the game instance
  const game = new Phaser.Game(config);

  // Initialize shared registry values for UI
  game.registry.set('score', 0);
  game.registry.set('lives', 3);
  game.registry.set('gameOver', false);
});