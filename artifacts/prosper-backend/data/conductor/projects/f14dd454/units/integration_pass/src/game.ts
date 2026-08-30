import Phaser from 'phaser';
import { PlayerController } from '../../player_controller/src';
import { CombatSystem } from '../../combat_system/src';
import { EnemyAI } from '../../enemy_ai/src';
import { BalanceValidator } from '../../balance_validator/src';
import { DesignSubagent } from '../../design_subagent/src';
import { AssetManifest } from '../../asset_manifest/src';

export class GameScene extends Phaser.Scene {
  private playerController!: PlayerController;
  private combatSystem!: CombatSystem;
  private enemyAI!: EnemyAI;
  private balanceValidator!: BalanceValidator;
  private designSubagent!: DesignSubagent;
  private assetManifest!: AssetManifest;

  constructor() {
    super('GameScene');
  }

  preload() {
    // Load assets using AssetManifest
    this.assetManifest = new AssetManifest(this);
    this.assetManifest.loadAssets();
  }

  create() {
    // Initialize systems
    this.designSubagent = new DesignSubagent(this);
    this.balanceValidator = new BalanceValidator(this);
    this.playerController = new PlayerController(this);
    this.combatSystem = new CombatSystem(this);
    this.enemyAI = new EnemyAI(this);

    // Wire systems together
    this.playerController.init();
    this.combatSystem.init();
    this.enemyAI.init();
    this.balanceValidator.init();
    this.designSubagent.init();
  }

  update(time: number, delta: number) {
    this.playerController.update(time, delta);
    this.combatSystem.update(time, delta);
    this.enemyAI.update(time, delta);
    this.balanceValidator.update(time, delta);
    this.designSubagent.update(time, delta);
  }
}