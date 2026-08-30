import Phaser from 'phaser';
import PlayerController from '../player_controller';
import LevelSystem from '../level_system';
import EnemyAI from '../enemy_ai';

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
  private player!: Phaser.GameObjects.Sprite;
  private level!: LevelSystem;
  private enemies!: EnemyAI[];

  preload() {
    this.load.image('sky', '../asset_manifest/sky.png');
    // Load other assets as defined in asset_manifest
  }

  create() {
    this.level = new LevelSystem(this);
    this.player = new PlayerController(this).player;
    this.enemies = EnemyAI.spawnEnemies(this, this.level.platforms);
  }

  update(time: number, delta: number) {
    this.player.update(delta);
    this.enemies.forEach(enemy => enemy.update(delta));
  }
}

const game = new Phaser.Game(config);