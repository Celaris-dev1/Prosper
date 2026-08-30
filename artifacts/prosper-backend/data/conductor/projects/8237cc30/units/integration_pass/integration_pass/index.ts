import Phaser from 'phaser';
import PlayerController from '../player_controller/PlayerController';
import LevelSystem from '../level_system/LevelSystem';
import EnemyAI from '../enemy_ai/EnemyAI';

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  scene: [PreloadScene, GameScene]
};

class PreloadScene extends Phaser.Scene {
  preload() {
    // Load assets from asset_manifest
    this.load.image('coin', '../asset_manifest/coin.png');
    // ...
  }
}

class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
    this.playerController = new PlayerController(this);
    this.levelSystem = new LevelSystem(this);
    this.enemyAI = new EnemyAI(this);
  }

  create() {
    this.levelSystem.loadLevel(1);
    this.playerController.create();
    this.enemyAI.spawnEnemies();
  }

  update(time, delta) {
    this.playerController.update(delta);
    this.enemyAI.update(delta);
  }
}

const game = new Phaser.Game(config);