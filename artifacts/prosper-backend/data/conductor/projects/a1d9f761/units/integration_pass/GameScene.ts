import Phaser from 'phaser';
import { PlayerController } from '../player_controller/PlayerController';
import { LevelSystem } from '../level_system/LevelSystem';
import { EnemyAI } from '../enemy_ai/EnemyAI';
import { CoinSystem } from '../coin_system/CoinSystem';
import { CombatSystem } from '../combat_system/CombatSystem';
import { UISystem } from '../ui_system/UISystem';
import { BackgroundSystem } from '../background_system/BackgroundSystem';
import { getAssets } from '../asset_manifest/AssetManifest';

export class GameScene extends Phaser.Scene {  preload() {
    const assets = getAssets();
    assets.forEach(asset => {
      if (asset.type === 'image') {
        this.load.image(asset.key, asset.path);
      } else if (asset.type === 'audio') {
        this.load.audio(asset.key, asset.path);
      }
    });
  }

  create() {
    // Background
    this.backgroundSystem = new BackgroundSystem(this);

    // Player (placeholder rectangle; real sprite from asset manifest)
    const playerSprite = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(playerSprite);
    const playerBody = playerSprite.body as Phaser.Physics.Arcade.Body;
    playerBody.setCollideWorldBounds(true);

    // Systems
    this.playerController = new PlayerController(this, playerSprite);
    this.levelSystem = new LevelSystem(this);
    this.enemyAI = new EnemyAI(this);
    this.coinSystem = new CoinSystem(this);
    this.combatSystem = new CombatSystem(this, playerSprite, this.enemyAI.getEnemies());
    this.uiSystem = new UISystem(this);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Wire events
    this.levelSystem.onPlatformGenerated((platform) => {
      this.physics.add.collider(playerSprite, platform);
    });
    this.coinSystem.onCoinCollected(() => {
      this.score += 10;
      this.uiSystem.updateScore(this.score);
    });
    this.combatSystem.onPlayerHit(() => {
      this.uiSystem.updateHealth(this.playerController.getHealth());
      if (this.playerController.getHealth() <= 0) {
        this.gameOver = true;
        this.uiSystem.showGameOver();
      }
    });

    // Start level generation
    this.levelSystem.start();
    this.enemyAI.start();
    this.coinSystem.start();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      if (this.cursors.space?.isDown) {
        this.scene.restart();
      }
      return;
    }

    // Input handling
    if (Phaser.Input.Keyboard.JustDown(this.cursors.space)) {
      this.playerController.jump();
    }
    if (this.cursors.down?.isDown) {
      this.playerController.slide();
    } else {
      this.playerController.stand();
    }

    // Update systems
    this.playerController.update(_delta);
    this.levelSystem.update(_delta);
    this.enemyAI.update(_delta);
    this.coinSystem.update(_delta);
    this.combatSystem.update(_delta);
    this.uiSystem.update(_delta);
    this.backgroundSystem.update(_delta);

    // Check fall off world
    if (this.playerController.getY() > this.scale.height + 100) {
      this.gameOver = true;
      this.uiSystem.showGameOver();
    }
  }

  private playerController!: PlayerController;
  private levelSystem!: LevelSystem;
  private enemyAI!: EnemyAI;
  private coinSystem!: CoinSystem;
  private combatSystem!: CombatSystem;
  private uiSystem!: UISystem;
  private backgroundSystem!: BackgroundSystem;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  
}