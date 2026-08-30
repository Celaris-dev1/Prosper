import Phaser from 'phaser';
import PlayerController from '../player_controller/PlayerController';
import LevelSystem from '../level_system/LevelSystem';
import EnemyAI from '../enemy_ai/EnemyAI';

const config = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { y: 300 },
      debug: false
    }
  },
  scene: [GameScene]
};

class GameScene extends Phaser.Scene {
  private playerController: PlayerController;
  private levelSystem: LevelSystem;
  private enemyAI: EnemyAI;

  constructor() {
    super('GameScene');
  }

  preload() {
    // Load assets as defined in asset_manifest
    // (Assuming asset_manifest provides a list of assets to load)
    const assets = await import('../asset_manifest/assets');
    assets.default.forEach(asset => this.load.setBaseURL(asset.baseURL).load.image(asset.key, asset.path));
  }

  create() {
    this.levelSystem = new LevelSystem(this);
    this.playerController = new PlayerController(this);
    this.enemyAI = new EnemyAI(this);

    // Initialize systems
    this.levelSystem.init();
    this.playerController.init();
    this.enemyAI.init();
  }

  update(time, delta) {
    this.playerController.update(time, delta);
    this.enemyAI.update(time, delta);
  }
}

const game = new Phaser.Game(config);