import { Game } from './scenes/Game';
import { Menu } from './scenes/Menu';
import { Preload } from './scenes/Preload';
import { GameOver } from './scenes/GameOver';
import { config } from './config';

const game = new Phaser.Game({
  type: Phaser.AUTO,
  parent: 'game',
  width: 800,
  height: 600,
  scene: [Preload, Menu, Game, GameOver],
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  input: {
    keyboard: true,
    mouse: true,
    touch: true
  },
  scene: {
    preload: Preload,
    create: Menu,
    update: Game
  }
});

game.config = config;