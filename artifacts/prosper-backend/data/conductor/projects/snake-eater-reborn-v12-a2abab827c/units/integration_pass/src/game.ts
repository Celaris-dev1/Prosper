import Phaser from 'phaser';
import { BootScene } from './scenes/BootScene';
import { GameScene } from '../../core_gameplay';
import { UIScene } from '../../ui_system';

export class Game {
  private phaserGame: Phaser.Game;

  constructor() {
    const config: Phaser.Types.Core.GameConfig = {
      type: Phaser.AUTO,
      width: 800,
      height: 600,
      parent: 'game-container',
      scene: [BootScene, GameScene, UIScene],
      physics: {
        default: 'arcade',
        arcade: {
          gravity: { y: 0 },
          debug: false
        }
      }
    };
    this.phaserGame = new Phaser.Game(config);
  }

  start(): void {
    // Phaser auto-starts the first scene in the list
  }
}