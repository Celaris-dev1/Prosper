import Phaser from 'phaser';
import PlayerController from './player/PlayerController';
import LevelSystem from './level/LevelSystem';
import EnemyAI from './enemy/EnemyAI';
import AssetManifest from '../asset_manifest/AssetManifest';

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
  scene: [PreloadScene, GameScene]
};

class PreloadScene extends Phaser.Scene {
  preload() {
    AssetManifest.loadAssets(this);
  }

  create() {
    this.scene.start('GameScene');
  }
}

class GameScene extends Phaser.Scene {
  private playerController: PlayerController;
  private levelSystem: LevelSystem;
  private enemyAI: EnemyAI;

  preload() {}

  create() {
    this.levelSystem = new LevelSystem(this);
    this.playerController = new PlayerController(this);
    this.enemyAI = new EnemyAI(this);

    this.levelSystem.setupLevel();
    this.playerController.setupPlayer();
    this.enemyAI.setupEnemies();
  }

  update(time, delta) {
    this.playerController.update(time, delta);
    this.enemyAI.update(time, delta);
  }
}

const game = new Phaser.Game(config);