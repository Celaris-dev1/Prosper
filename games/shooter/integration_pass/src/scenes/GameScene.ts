import Phaser from 'phaser';
import { PlayerController } from '../player_controller/PlayerController';
import { CombatSystem } from '../combat_system/CombatSystem';
import { EnemyAI } from '../enemy_ai/EnemyAI';
import { BalanceValidator } from '../balance_validator/BalanceValidator';
import { assetManifest } from '../asset_manifest/assetManifest';
import { design } from '../design_subagent/design';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets from manifest
    assetManifest.forEach((asset) => {
      if (asset.type === 'image') {
        this.load.image(asset.key, asset.url);
      } else if (asset.type === 'audio') {
        this.load.audio(asset.key, asset.url);
      }
    });
  }

  create() {
    // Initialize systems
    this.playerController = new PlayerController(this);
    this.combatSystem = new CombatSystem(this);
    this.enemyAI = new EnemyAI(this);
    this.balanceValidator = new BalanceValidator(this);

    // Bind input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Set up score display
    this.score = 0;
    this.gameOver = false;

    // Start enemy waves
    this.enemyAI.startWaves();

    // Validate balance (optional, can be called at runtime)
    this.balanceValidator.validate();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Update player movement and shooting
    this.playerController.update(this.cursors, _time, _delta);

    // Update enemies
    this.enemyAI.update(_time, _delta);

    // Handle collisions and combat
    this.combatSystem.update(_time, _delta);

    // Update score based on combat events
    this.score = this.combatSystem.getScore();

    // Check game over condition
    if (this.playerController.isDestroyed()) {
      this.gameOver = true;
      this.scene.restart();
    }
  }

  private playerController!: PlayerController;
  private combatSystem!: CombatSystem;
  private enemyAI!: EnemyAI;
  private balanceValidator!: BalanceValidator;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}