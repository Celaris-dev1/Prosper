import Phaser from 'phaser';
import { PlayerController } from '../../player_controller';
import { CombatSystem } from '../../combat_system';
import { EnemyAI } from '../../enemy_ai';
import { InventorySystem } from '../../inventory_system';
import { BalanceValidator } from '../../balance_validator';

export class GameScene extends Phaser.Scene {  preload() {
    // Load placeholder assets (replace with actual asset manifest in production)
    this.load.image('player', 'assets/player.png');
    this.load.image('enemy', 'assets/enemy.png');
  }

  create() {
    // Initialize systems
    this.playerController = new PlayerController();
    this.combatSystem = new CombatSystem();
    this.enemyAI = new EnemyAI();
    this.inventorySystem = new InventorySystem();
    this.balanceValidator = new BalanceValidator();

    // Validate initial stats
    const initialStats = { health: 100, attack: 10, defense: 5 };
    this.balanceValidator.validateStats(initialStats);

    // Create player
    this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);

    // Create enemies
    for (let i = 0; i < 3; i++) {
      const enemy = this.add.rectangle(100 + i * 150, 100, 32, 32, 0xff6666);
      this.physics.add.existing(enemy);
      this.enemies.push(enemy);
    }

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Add item to inventory
    this.inventorySystem.addItem({ id: 'health_potion', name: 'Health Potion', effect: 20 });

    // Score text
    this.scoreText = this.add.text(16, 16, `Score: ${this.score}`, {
      fontSize: '24px',
      color: '#ffffff'
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Update player controller
    this.playerController.update(delta);

    // Move player based on input
    const speed = 200;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * (delta / 1000);
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * (delta / 1000);
    }
    if (this.cursors.up.isDown) {
      this.player.y -= speed * (delta / 1000);
    } else if (this.cursors.down.isDown) {
      this.player.y += speed * (delta / 1000);
    }

    // Update enemies
    for (const enemy of this.enemies) {
      this.enemyAI.update(enemy, this.player);
    }

    // Check combat
    for (const enemy of this.enemies) {
      if (Phaser.Math.Distance.Between(this.player.x, this.player.y, enemy.x, enemy.y) < 40) {
        this.combatSystem.performAttack(this.player, enemy);
        this.score += 10;
        enemy.destroy();
        this.enemies = this.enemies.filter(e => e !== enemy);
        break;
      }
    }

    // Update score text
    this.scoreText.setText(`Score: ${this.score}`);

    // Win condition
    if (this.enemies.length === 0) {
      this.gameOver = true;
      this.scoreText.setText(`You win! Final Score: ${this.score}`);
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score: number = 0;
  private gameOver: boolean = false;
  private scoreText!: Phaser.GameObjects.Text;
  private playerController!: PlayerController;
  private combatSystem!: CombatSystem;
  private enemyAI!: EnemyAI;
  private inventorySystem!: InventorySystem;
  private balanceValidator!: BalanceValidator;
  private enemies: Phaser.GameObjects.Rectangle[] = [];

  constructor() {
    super('GameScene');
  }

  

  

  
}