import Phaser from 'phaser';
import { PlayerController } from './player_controller';
import { LevelSystem } from './level_system';
import { EnemyAI } from './enemy_ai';
import { DesignConfig } from './design_subagent';

export class GameScene extends Phaser.Scene {
  private playerController!: PlayerController;
  private levelSystem!: LevelSystem;
  private enemyAI!: EnemyAI;
  private designConfig!: DesignConfig;

  constructor() {
    super('GameScene');
  }

  init(data: any): void {
    this.designConfig = new DesignConfig();
  }

  create(): void {
    this.playerController = new PlayerController(this);
    this.levelSystem = new LevelSystem(this);
    this.enemyAI = new EnemyAI(this);

    this.physics.add.collider(
      this.playerController.getSprite(),
      this.enemyAI.getGroup(),
      this.handleCollision,
      undefined,
      this
    );
  }

  update(time: number, delta: number): void {
    this.playerController.update(time, delta);
    this.levelSystem.update(time, delta);
    this.enemyAI.update(time, delta);
  }

  private handleCollision(): void {
    this.scene.restart();
  }
}