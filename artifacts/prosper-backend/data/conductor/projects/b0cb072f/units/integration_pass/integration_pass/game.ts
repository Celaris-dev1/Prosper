import Phaser from 'phaser';
import PlayerController from '../player_controller';
import LevelSystem from '../level_system';
import EnemyAI from '../enemy_ai';

export class Game extends Phaser.Game {
  constructor() {
    super({
      type: Phaser.CANVAS,
      parent: 'game-container',
      width: 800,
      height: 600,
      scene: [Preload, Play],
      physics: {
        default: 'arcade',
        arcade: {
          gravity: { y: 200 }
        }
      }
    });
  }
}

class Preload extends Phaser.Scene {
  preload() {
    // Load assets as defined in asset_manifest
    this.load.image('coin', '../assets/coin.png');
    this.load.image('platform', '../assets/platform.png');
    this.load.image('flag', '../assets/flag.png');
  }

  create() {
    this.scene.start('Play');
  }
}

class Play extends Phaser.Scene {
  constructor() {
    super({ key: 'Play' });
    this.playerController = new PlayerController(this);
    this.levelSystem = new LevelSystem(this);
    this.enemyAI = new EnemyAI(this);
  }

  preload() {}

  create() {
    this.levelSystem.createLevel();
    this.playerController.createPlayer();
    this.enemyAI.spawnEnemies();
  }

  update(time, delta) {
    this.playerController.update(time, delta);
    this.enemyAI.update(time, delta);
  }
}