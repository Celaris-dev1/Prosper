import Phaser from 'phaser';
import {
  PlayerController,
  CombatSystem,
  EnemyAI,
  AssetManifest,
  BalanceValidator
} from '../dependencies';

export class GameScene extends Phaser.Scene {
  private playerController!: PlayerController;
  private combatSystem!: CombatSystem;
  private enemyAI!: EnemyAI;
  private assetManifest!: AssetManifest;
  private balanceValidator!: BalanceValidator;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    this.assetManifest = new AssetManifest(this);
    this.assetManifest.loadAssets();
  }

  create(): void {
    this.playerController = new PlayerController(this);
    this.combatSystem = new CombatSystem(this);
    this.enemyAI = new EnemyAI(this);
    this.balanceValidator = new BalanceValidator();

    // Wire systems together
    this.playerController.onShoot(() => {
      this.combatSystem.fireLaser(this.playerController.getPosition());
    });

    this.enemyAI.onEnemySpawn((enemy) => {
      this.combatSystem.registerEnemy(enemy);
    });

    this.combatSystem.onEnemyDestroyed((score) => {
      this.playerController.addScore(score);
    });

    // Validate balance
    this.balanceValidator.validate(this.combatSystem.getStats());
  }

  update(time: number, delta: number): void {
    this.playerController.update(time, delta);
    this.enemyAI.update(time, delta);
    this.combatSystem.update(time, delta);
  }
}