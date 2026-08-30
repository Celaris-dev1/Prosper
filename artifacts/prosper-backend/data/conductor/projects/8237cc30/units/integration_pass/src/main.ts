import Phaser from 'phaser';
import PlayerController from './PlayerController';
import LevelSystem from './LevelSystem';
import EnemyAI from './EnemyAI';

const config = {
  type: Phaser.CANVAS,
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
    this.load.image('coin', 'assets/coin.png');
    this.load.image('flag', 'assets/flag.png');
    // Load other assets as needed
  }

  create() {
    this.level = new LevelSystem(this);
    this.player = new PlayerController(this, 100, 100).getPlayer();
    this.enemies = EnemyAI.spawnEnemies(this, 5);
    this.physics.add.collider(this.player, this.level.getPlatforms());
    this.physics.add.collider(this.enemies, this.level.getPlatforms());
    this.physics.add.collider(this.player, this.enemies, (player, enemy) => {
      // Handle collision with enemies
      console.log('Player hit by enemy');
      // Implement game logic for collision (e.g., reduce lives)
    });
  }

  update(time: number, delta: number) {
    this.player.update(time, delta);
    this.enemies.forEach(enemy => enemy.update(time, delta));
  }
}

const game = new Phaser.Game(config);