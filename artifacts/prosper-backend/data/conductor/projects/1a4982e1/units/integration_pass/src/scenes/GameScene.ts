import Phaser from 'phaser';
import { PlayerController } from '../systems/player_controller';
import { CombatSystem } from '../systems/combat_system';
import { EnemyAI } from '../systems/enemy_ai';
import { BalanceValidator } from '../systems/balance_validator';
import { assetManifest } from '../assets/asset_manifest';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets from manifest
    this.load.image('player', assetManifest.playerShip);
    this.load.image('enemy', assetManifest.enemyShip);
    this.load.image('bullet', assetManifest.bullet);
    this.load.image('enemyBullet', assetManifest.enemyBullet);
    this.load.audio('shoot', assetManifest.shootSound);
    this.load.audio('explosion', assetManifest.explosionSound);
  }

  create() {
    // Initialize systems
    this.player = new PlayerController(this);
    this.combat = new CombatSystem(this);
    this.enemyAI = new EnemyAI(this);
    this.balance = new BalanceValidator(this);

    // Setup input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Initialize score and lives display
    this.score = 0;
    this.lives = 3;
    this.gameOver = false;
    this.wave = 1;

    // Start first wave
    this.enemyAI.startWave(this.wave);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Update player movement and shooting
    this.player.update(this.cursors, this.spaceKey, _time);

    // Update enemies
    this.enemyAI.update(_time, _delta);

    // Update combat (collisions, bullets)
    this.combat.update();

    // Check game over condition
    if (this.lives <= 0) {
      this.gameOver = true;
      this.showGameOver();
    }

    // Check wave cleared
    if (this.enemyAI.isWaveCleared()) {
      this.wave++;
      this.balance.adjustDifficulty(this.wave);
      this.enemyAI.startWave(this.wave);
    }
  }

  private player!: PlayerController;
  private combat!: CombatSystem;
  private enemyAI!: EnemyAI;
  private balance!: BalanceValidator;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private score: number = 0;
  private lives: number = 3;
  private gameOver: boolean = false;
  private wave: number = 1;

  constructor() {
    super('GameScene');
  }

  

  

  

  // Called by CombatSystem when a bullet hits an enemy
  addScore(points: number) {
    this.score += points;
  }

  // Called by CombatSystem when the player is hit
  loseLife() {
    this.lives--;
  }

  private showGameOver() {
    this.add.text(this.cameras.main.centerX, this.cameras.main.centerY, 'GAME OVER', { fontSize: '64px', color: '#ff0000' }).setOrigin(0.5);
    this.add.text(this.cameras.main.centerX, this.cameras.main.centerY + 80, `Score: ${this.score}`, { fontSize: '32px', color: '#ffffff' }).setOrigin(0.5);
    this.input.keyboard.once('keydown-ENTER', () => {
      this.scene.restart();
    });
  }
}