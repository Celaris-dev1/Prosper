import Phaser from 'phaser';
import { GameConfig } from './game';

// Entry point for the game
window.addEventListener('load', () => {
  const game = new Phaser.Game(GameConfig);
});