import Phaser from 'phaser';
import PlayerController from '../player_controller';
import LevelSystem from '../level_system';
import EnemyAI from '../enemy_ai';

// Define interfaces for the systems (assuming they export classes)
interface IPlayerController {
  create(scene: Phaser.Scene): void;
  update(time: number, delta: number): void;
  getPlayer(): Phaser.Physics.Arcade.Sprite;
}

interface ILevelSystem {
  create(scene: Phaser.Scene): void;
  update(time: number, delta: number): void;
  getPlatforms(): Phaser.Physics.Arcade.StaticGroup;
  getCoins(): Phaser.Physics.Arcade.Group;
}

interface IEnemyAI {
  create(scene: Phaser.Scene): void;
  update(time: number, delta: number): void;
  getEnemies(): Phaser.Physics.Arcade.Group;
}

export default class GameScene extends Phaser.Scene {
  private playerController!: IPlayerController;
  private levelSystem!: ILevelSystem;
  private enemyAI!: IEnemyAI;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;

  constructor() {
    super('GameScene');
  }

  create() {
    // Initialize systems
    this.playerController = new PlayerController();
    this.levelSystem = new LevelSystem();
    this.enemyAI = new EnemyAI();

    // Create systems
    this.levelSystem.create(this);
    this.playerController.create(this);
    this.enemyAI.create(this);

    // Setup collisions
    const player = this.playerController.getPlayer();
    const platforms = this.levelSystem.getPlatforms();
    const coins = this.levelSystem.getCoins();
    const enemies = this.enemyAI.getEnemies();

    this.physics.add.collider(player, platforms);
    this.physics.add.collider(enemies, platforms);
    this.physics.add.overlap(player, coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(player, enemies, this.hitEnemy, undefined, this);

    // Score text
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '32px', color: '#fff' });
  }

  update(time: number, delta: number) {
    this.playerController.update(time, delta);
    this.levelSystem.update(time, delta);
    this.enemyAI.update(time, delta);
  }

  private collectCoin(player: Phaser.Physics.Arcade.Sprite, coin: Phaser.Physics.Arcade.Sprite) {
    coin.disableBody(true, true);
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private hitEnemy(player: Phaser.Physics.Arcade.Sprite, enemy: Phaser.Physics.Arcade.Sprite) {
    this.scene.restart();
  }
}