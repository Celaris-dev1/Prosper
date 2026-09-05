import Phaser from 'phaser';
import { PlayerController } from '../player_controller/PlayerController';
import { LevelSystem } from '../level_system/LevelSystem';
import { EnemyAI } from '../enemy_ai/EnemyAI';
import { CoinSystem } from '../coin_system/CoinSystem';
import { CombatSystem } from '../combat_system/CombatSystem';
import { UISystem } from '../ui_system/UISystem';
import { BackgroundSystem } from '../background_system/BackgroundSystem';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets from asset manifest (simplified)
    this.load.image('player', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    this.load.image('enemy', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    this.load.image('coin', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    this.load.image('platform', 'asset_manifest/assets/downloaded/hint_platform_tile/platform-fortified.png');
    this.load.image('background', 'asset_manifest/assets/downloaded/hint_background_layer/template-floor-layer-hole.png');
    this.load.audio('jump', 'assets/jump.wav');
    this.load.audio('coin', 'assets/coin.wav');
    this.load.audio('hit', 'assets/hit.wav');
  }

  create() {
    // Initialize systems
    this.backgroundSystem = new BackgroundSystem(this);
    this.levelSystem = new LevelSystem(this);
    this.player = new PlayerController(this);
    this.enemyAI = new EnemyAI(this);
    this.coinSystem = new CoinSystem(this);
    this.combatSystem = new CombatSystem(this);
    this.uiSystem = new UISystem(this);

    // Set up input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Initialize score and game state
    this.score = 0;
    this.gameOver = false;

    // Start level generation
    this.levelSystem.start();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Update background
    this.backgroundSystem.update(_delta);

    // Update level (platforms, gaps)
    this.levelSystem.update(_delta);

    // Update player (movement, jumping, sliding)
    this.player.update(this.cursors, _delta);

    // Update enemies
    this.enemyAI.update(_delta);

    // Update coins
    this.coinSystem.update(_delta);

    // Update combat (collisions, attacks)
    this.combatSystem.update(this.player, this.enemyAI, _delta);

    // Update UI (score, health)
    this.uiSystem.update(this.score, this.player.getHealth(), _delta);

    // Check for game over condition
    if (this.player.isDead()) {
      this.gameOver = true;
      this.uiSystem.showGameOver();
    }
  }

  private player!: PlayerController;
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