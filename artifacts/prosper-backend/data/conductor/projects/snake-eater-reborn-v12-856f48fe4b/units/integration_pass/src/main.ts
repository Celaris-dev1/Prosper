import Phaser from 'phaser';
import { gameConfig } from './config';

window.addEventListener('load', () => {
  const game = new Phaser.Game(gameConfig);
  // Expose game instance for debugging and testing
  (window as any).game = game;
});