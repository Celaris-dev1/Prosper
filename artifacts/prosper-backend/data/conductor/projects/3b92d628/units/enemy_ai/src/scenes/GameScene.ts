import Phaser from 'phaser';
import { Enemy, Boss } from '../enemies/Enemies.js';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Ground line
    this.add.rectangle(400, this.groundY, 800, 10, 0x00aa00);

    // Player rectangle
    this.player = this.add.rectangle(100, this.groundY - 20, 32, 32, 0x66ccff);
    this.player.setDepth(1);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Enemies
    const playerRef = this.player;
    this.enemies.push(
      new Enemy(this, 300, this.groundY - 15, 24, 24, 0xff0000, playerRef, 200, 600, 60, 150),
      new Enemy(this, 500, this.groundY - 15, 24, 24, 0xff8800, playerRef, 300, 700, 80, 180),
      new Boss(this, 700, this.groundY - 30, 40, 40, 0xaa00ff, playerRef, 400, 750, 120)
    );

    // Score text
    this.add.text(10, 10, 'Score: 0', { font: '16px monospace', color: '#fff' });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement (left/right)
    const speed = 200;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * (delta / 1000);
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * (delta / 1000);
    }

    // Clamp player to screen
    this.player.x = Phaser.Math.Clamp(this.player.x, 20, 780);
    this.player.y = this.groundY - 20;

    // Update enemies
    for (const enemy of this.enemies) {
      enemy.tick(time, delta);
    }

    // Simple collision detection (player vs enemy)
    for (const enemy of this.enemies) {
      const ex = enemy.getX();
      const ey = enemy.getY();
      const dx = this.player.x - ex;
      const dy = this.player.y - ey;
      const dist = Math.sqrt(dx * dx + dy * dy);
      if (dist < 30) {
        this.gameOver = true;
        this.add.text(300, 250, 'GAME OVER', { font: '48px monospace', color: '#ff0000' });
        break;
      }
    }

    // Update score (just for demo)
    this.score += 1;
    this.children.list.forEach((child) => {
      if (child instanceof Phaser.GameObjects.Text && child.text.startsWith('Score:')) {
        child.setText(`Score: ${this.score}`);
      }
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private enemies: (Enemy | Boss)[] = [];
  private groundY: number;
  private score: number;
  private gameOver: boolean;

  constructor() {
    super('GameScene');
    this.groundY = 500;
    this.score = 0;
    this.gameOver = false;
  }

  

  

  
}

// Boot the game when this module loads
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#222222',
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH
  },
  scene: [GameScene]
};

new Phaser.Game(config);