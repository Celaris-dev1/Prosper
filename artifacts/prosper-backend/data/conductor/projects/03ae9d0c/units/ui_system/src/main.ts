import Phaser from 'phaser';
import { createGameConfig } from './config';

// Wait for the DOM to be ready before starting the game.
window.addEventListener('load', () => {
  const config = createGameConfig();
  // eslint-disable-next-line no-new
  new Phaser.Game(config);
});