import Phaser from 'phaser';
import { phaserConfig } from './config';
import { Game } from './game';

class BootScene extends Phaser.Scene {
  constructor() {
    super({ key: 'BootScene' });
  }

  preload(): void {
    // Preload any assets here if needed
  }

  create(): void {
    this.scene.start('GameScene');
  }
}

class GameScene extends Phaser.Scene {
  constructor() {
    super({ key: 'GameScene' });
  }
}

const config: Phaser.Types.Core.GameConfig = {
  ...phaserConfig,
  scene: [BootScene, GameScene]
};

new Phaser.Game(config);