import { gameConfig } from './src/config';
import { Phaser } from './phaser-shim';

export function boot() {
  const game = new Phaser.Game(gameConfig);
  return game;
}