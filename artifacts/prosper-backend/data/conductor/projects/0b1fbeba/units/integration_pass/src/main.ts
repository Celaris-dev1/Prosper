import Phaser from 'phaser';
import { GameConfig } from './game';

window.addEventListener('load', () => {
  const game = new Phaser.Game(GameConfig);
});