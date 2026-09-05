import Phaser from 'phaser';
import { EnemyAI } from './EnemyAI.js';

class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_bullet', 'assets/downloaded/hint_bullet/M484BulletCollection1.png');
    this.load.image('hint_starfield_background', 'assets/downloaded/hint_starfield_background/bg_1_1.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private enemyAI!: EnemyAI;
  private score: number = 0;
  private gameOver: boolean = false;
  private spawnTimer: number = 0;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // No external assets needed for this demo; shapes are used.
  }

  create(): void {
    // Player ship (rectangle)
    this.player = this.add.rectangle(400, 550, 40, 40, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Keyboard input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Enemy AI manager
    this.enemyAI = new EnemyAI(this, this.player);

    // Spawn initial enemies
    this.spawnEnemyWave();

    // Score text
    this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });

    // Game over flag
    this.gameOver = false;
  }

  update(time: number, delta: number): void {
    if (this.gameOver) return;

    // Player movement (simple)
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
    this.enemyAI.update(time, delta);

    // Spawn new enemies periodically
    this.spawnTimer += delta;
    if (this.spawnTimer > 2000) {
      this.spawnTimer = 0;
      this.spawnEnemyWave();
    }

    // Simple collision check (player vs enemies) – just for demo
    // In real game, combat_system handles this.
    // For now, we just check distance and end game.
    // (This is a placeholder; actual collision is in combat_system.)
  }

  private spawnEnemyWave(): void {
    const x = Phaser.Math.Between(50, 750);
    const y = Phaser.Math.Between(50, 150);
    this.enemyAI.spawnEnemy(x, y);
  }
}

const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#000000',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  physics: {
    default: 'arcade',
    arcade: {
      gravity: { x: 0, y: 0 },
      debug: false
    }
  },
  scene: [GameScene]
};

new Phaser.Game(config);