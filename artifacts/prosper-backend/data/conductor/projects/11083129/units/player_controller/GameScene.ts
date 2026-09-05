import Phaser from 'phaser';

/**
 * Simple player controller handling movement, dodge‑roll with i‑frames,
 * and a tiny state machine for animation (tint change).
 */
class PlayerController {
  /**
   * @param {Phaser.Scene} scene
   * @param {Phaser.GameObjects.Rectangle} sprite
   */
  constructor(scene, sprite) {
    this.scene = scene;
    this.sprite = sprite;
    this.cursors = scene.input.keyboard.createCursorKeys();
    this.rollKey = scene.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);
    this.speed = 200;
    this.rollSpeed = 400;
    this.isRolling = false;
    this.rollTimer = 0;
    this.iFrame = false;
  }

  update(delta) {
    const dt = delta / 1000;
    let vx = 0;
    let vy = 0;

    if (!this.isRolling) {
      if (this.cursors.left.isDown) vx -= this.speed;
      if (this.cursors.right.isDown) vx += this.speed;
      if (this.cursors.up.isDown) vy -= this.speed;
      if (this.cursors.down.isDown) vy += this.speed;

      // Start dodge roll
      if (Phaser.Input.Keyboard.JustDown(this.rollKey) && (vx !== 0 || vy !== 0)) {
        this.isRolling = true;
        this.iFrame = true;
        this.rollTimer = 300; // ms
        // Normalize direction for consistent roll speed
        const len = Math.hypot(vx, vy);
        this.rollDirX = vx / len;
        this.rollDirY = vy / len;
        // Visual cue for roll (tint)
        this.sprite.setFillStyle(0xffaa00);
      }
    } else {
      // Rolling movement
      vx = this.rollDirX * this.rollSpeed;
      vy = this.rollDirY * this.rollSpeed;
      this.rollTimer -= delta;
      if (this.rollTimer <= 0) {
        this.isRolling = false;
        this.iFrame = false;
        this.sprite.setFillStyle(0x66ccff); // back to normal color
      }
    }

    this.sprite.x += vx * dt;
    this.sprite.y += vy * dt;

    // Keep player within bounds
    const bounds = this.scene.cameras.main;
    this.sprite.x = Phaser.Math.Clamp(this.sprite.x, 0, bounds.width);
    this.sprite.y = Phaser.Math.Clamp(this.sprite.y, 0, bounds.height);
  }
}

/**
 * Main game scene containing the player and simple scoring.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Player rectangle
    this.player = this.add.rectangle(400, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    this.playerBody = this.player.body;
    this.playerBody.setCollideWorldBounds(true);

    // Controller
    this.controller = new PlayerController(this, this.player);

    // Simple score text
    this.score = 0;
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      font: '16px Arial',
      color: '#ffffff'
    });

    // Example: spawn a moving "enemy" that the player can roll through (i‑frame)
    this.enemy = this.add.rectangle(200, 150, 32, 32, 0xff0000);
    this.physics.add.existing(this.enemy);
    this.enemyBody = this.enemy.body;
    this.enemyBody.setVelocity(100, 80).setBounce(1, 1).setCollideWorldBounds(true);

    // Collision handling (ignored during roll)
    this.physics.add.collider(this.player, this.enemy, () => {
      if (!this.controller.iFrame) {
        this.score = Math.max(0, this.score - 10);
        this.scoreText.setText('Score: ' + this.score);
      }
    });
  }

  update(_time: number, _delta: number) {
    // Drive player movement and roll logic
    this.controller.update(delta);

    // Simple scoring: increase over time
    this.score += delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));
  }

  constructor() {
    super('GameScene');
  }

  

  

  
}