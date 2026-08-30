import Phaser from 'phaser';
import { PlayerController } from '../player_controller';
import { LevelSystem } from '../level_system';
import { EnemyAI } from '../enemy_ai';

export class GameScene extends Phaser.Scene {
  private playerController!: PlayerController;
  private levelSystem!: LevelSystem;
  private enemyAI!: EnemyAI;

  constructor() {
    super('GameScene');
  }

  create(): void {
    // Initialize systems
    this.playerController = new PlayerController(this);
    this.levelSystem = new LevelSystem(this);
    this.enemyAI = new EnemyAI(this);

    // Set up input
    this.input.on('pointerdown', () => {
      this.playerController.flap();
    });

    // Start level
    this.levelSystem.startLevel(1);
  }

  update(time: number, delta: number): void {
    this.playerController.update(delta);
    this.levelSystem.update(delta);
    this.enemyAI.update(delta);

    // Check collisions
    this.physics.overlap(
      this.playerController.getSprite(),
      this.enemyAI.getAsteroids(),
      this.handleCollision,
      undefined,
      this
    );
  }

  private handleCollision(): void {
    this.scene.restart();
  }
}