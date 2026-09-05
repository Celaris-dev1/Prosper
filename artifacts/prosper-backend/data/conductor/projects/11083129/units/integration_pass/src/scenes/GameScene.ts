import Phaser from 'phaser';
import {
  PlayerController,
  CombatSystem,
  EnemyAI,
  InventorySystem,
  validateBalance,
  BALANCE_CONSTANTS,
  ASSET_MANIFEST,
} from '../integrations';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets from the manifest
    ASSET_MANIFEST.images.forEach((img: { key: string; path: string }) => {
      this.load.image(img.key, img.path);
    });
    ASSET_MANIFEST.audio.forEach((aud: { key: string; path: string }) => {
      this.load.audio(aud.key, aud.path);
    });
  }

  create() {
    // Validate balance constants before use
    validateBalance(BALANCE_CONSTANTS);

    // Create player
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Create a few enemies
    this.enemies = [];
    for (let i = 0; i < 5; i++) {
      const enemy = this.add.rectangle(600 + i * 80, 300, 32, 32, 0xff6666);
      this.physics.add.existing(enemy);
      this.enemies.push(enemy);
    }

    // Initialize all systems
    this.playerController = new PlayerController(this);
    this.combatSystem = new CombatSystem({
      player: this.player,
      enemies: this.enemies,
      onEnemyHit: (enemy: Phaser.GameObjects.Rectangle) => {
        enemy.destroy();
      },
      onPlayerHit: () => {
        this.gameOver = true;
      }
    });
    this.enemyAI = new EnemyAI(this);
    this.inventorySystem = new InventorySystem(this);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Score and game state
    this.score = 0;
    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement via controller
    this.playerController.update(this.player, this.cursors, _delta);

    // Combat input (space for attack)
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
      this.combatSystem.attack(this.player, this.enemies);
    }

    // Enemy AI
    this.enemyAI.update(this.enemies, this.player, _delta);

    // Collision detection
    this.physics.overlap(this.player, this.enemies, () => {
      this.gameOver = true;
    });

    // Increment score over _time
    this.score += _delta * 0.01;
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private playerController!: PlayerController;
  private combatSystem!: CombatSystem;
  private enemyAI!: EnemyAI;
  private inventorySystem!: InventorySystem;
  private enemies: Phaser.GameObjects.Rectangle[] = [];
  private score: number = 0;
  private gameOver: boolean = false;
  private spaceKey!: Phaser.Input.Keyboard.Key;

  constructor() {
    super('GameScene');
  }

  

  

  
}