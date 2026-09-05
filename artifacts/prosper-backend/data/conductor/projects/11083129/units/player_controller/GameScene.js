import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Load a simple pixel texture for the player (32x32 blue square)
    this.textures.generate('player', { data: ['1111','1111','1111','1111'], pixelWidth: 8, pixelHeight: 8 });
    // Load a simple sound for the roll (optional)
    // this.load.audio('roll', 'assets/roll.wav');
  }

  create() {
    // Enable Arcade physics
    this.physics.world.setBounds(0, 0, this.scale.width, this.scale.height);

    // Create player sprite with physics body
    this.player = this.physics.add.sprite(100, this.scale.height / 2, 'player')
      .setCollideWorldBounds(true)
      .setSize(32, 32)
      .setOffset(0, 0);

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();
    this.rollKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Simple score text
    this.score = 0;
    this.scoreText = this.add.text(10, 10, 'Score: 0', { font: '16px Arial', fill: '#ffffff' });

    // Example obstacle
    this.obstacle = this.physics.add.staticRectangle(this.scale.width - 100, this.scale.height / 2, 40, 40, 0xff0000);
    this.physics.add.collider(this.player, this.obstacle, this.handleCollision, undefined, this);
  }

  update(_time: number, _delta: number) {
    const speed = 200;
    const rollSpeed = 400;
    const rollDuration = 200; // ms

    if (this.isRolling) {
      // Continue rolling, ignore normal movement
      this.player.setVelocityX(this.player.body.velocity.x > 0 ? rollSpeed : -rollSpeed);
      this.rollTimer += delta;
      if (this.rollTimer >= rollDuration) {
        this.isRolling = false;
        this.rollTimer = 0;
        this.player.setVelocityX(0);
      }
      return;
    }

    // Horizontal movement
    if (this.cursors.left.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    // Vertical movement
    if (this.cursors.up.isDown) {
      this.player.setVelocityY(-speed);
    } else if (this.cursors.down.isDown) {
      this.player.setVelocityY(speed);
    } else {
      this.player.setVelocityY(0);
    }

    // Dodge roll (i‑frame)
    if (Phaser.Input.Keyboard.JustDown(this.rollKey) && (this.cursors.left.isDown || this.cursors.right.isDown)) {
      this.isRolling = true;
      this.rollTimer = 0;
      // Optional: play roll sound
      // this.sound.play('roll');
    }

    // Simple scoring: increase over time
    this.score += delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));
  }

  constructor() {
    super('GameScene');
    /** @type {Phaser.GameObjects.Rectangle} */
    this.player = null;
    /** @type {Phaser.Types.Input.Keyboard.CursorKeys} */
    this.cursors = null;
    this.isRolling = false;
    this.rollTimer = 0;
  }

  

  

  handleCollision() {
    this.scene.restart(); // restart on collision for demo purposes
  }

  
}