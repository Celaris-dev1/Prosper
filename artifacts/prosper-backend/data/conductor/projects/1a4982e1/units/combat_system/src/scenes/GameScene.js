import Phaser from 'phaser';
import { CombatSystem } from '../../combat_system.ts';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_bullet', 'assets/downloaded/hint_bullet/M484BulletCollection1.png');
    this.load.image('hint_starfield_background', 'assets/downloaded/hint_starfield_background/bg_1_1.png');
  }

  create() {
    // Player ship (rectangle placeholder)
    this.player = this.add.rectangle(400, 550, 40, 30, 0x66ccff);
    this.player.setDepth(10);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Score and lives
    this.score = 0;
    this.lives = 3;
    this.gameOver = false;

    // UI text
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', fill: '#fff' });
    this.livesText = this.add.text(16, 40, 'Lives: 3', { fontSize: '20px', fill: '#fff' });
    this.gameOverText = this.add.text(400, 300, '', { fontSize: '48px', fill: '#ff0000' }).setOrigin(0.5);

    // Combat system
    this.combat = new CombatSystem(this, this.player);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement (simple; could be replaced by player_controller)
    const speed = 300;
    if (this.cursors.left.isDown) {
      this.player.x -= speed * _delta / 1000;
    } else if (this.cursors.right.isDown) {
      this.player.x += speed * _delta / 1000;
    }
    this.player.x = Phaser.Math.Clamp(this.player.x, 20, 780);

    // Fire on space
    if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
      this.combat.fireBullet();
    }

    // Update combat system
    this.combat.update(_time, _delta);

    // Update UI
    this.scoreText.setText(`Score: ${this.score}`);
    this.livesText.setText(`Lives: ${this.lives}`);

    // Check game over
    if (this.lives <= 0) {
      this.gameOver = true;
      this.gameOverText.setText('GAME OVER');
    }
  }

  constructor() {
    super('GameScene');
  }

  

  

  
}