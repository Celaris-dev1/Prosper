import Phaser from 'phaser';
import { gameConfig } from './game';

// Entry point for the Phaser game
window.addEventListener('load', () => {
  const game = new Phaser.Game(gameConfig);
});