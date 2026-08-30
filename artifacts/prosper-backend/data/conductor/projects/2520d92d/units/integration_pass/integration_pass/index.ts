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
    // Load assets as defined in asset_manifest
    this.load.assetsFromManifest(this.cache.manifest);
  }

  create() {
    this.level = new LevelSystem(this);
    this.player = new PlayerController(this).create();
    this.enemies = EnemyAI.spawnEnemies(this, 5);
    
    // Example interaction: Player collides with enemies
    this.physics.add.collider(this.player, this.enemies, (player, enemy) => {
      console.log('Collision detected!');
      // Implement game logic for collision (e.g., reduce lives)
    });
  }

  update(time: number, delta: number) {
    this.player.update(time, delta);
    this.enemies.forEach(enemy => enemy.update(time, delta));
  }
}

const game = new Phaser.Game(config);