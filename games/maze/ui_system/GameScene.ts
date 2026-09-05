import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Load a simple tile for the player (could be replaced with a sprite)
    this.load.image('player', 'https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/phaser-dude.png');
    // Load a simple tile for the key (placeholder)
    this.load.image('key', 'https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/key.png');
    // Load a simple tile for the exit door (placeholder)
    this.load.image('door', 'https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/door.png');
  }

  create() {
    // Player
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // HUD
    this.scoreText = this.add.text(10, 10, `Score: ${this.score}`, {
      font: '16px Arial',
      color: '#ffffff',
    }).setScrollFactor(0);

    this.timerText = this.add.text(10, 30, `Time: ${this.timeLeft}`, {
      font: '16px Arial',
      color: '#ffffff',
    }).setScrollFactor(0);

    // Simple timer event
    this.time.addEvent({
      delay: 1000,
      callback: () => {
        if (!this.gameOver) {
          this.timeLeft--;
          this.timerText.setText(`Time: ${this.timeLeft}`);
          if (this.timeLeft <= 0) {
            this.endGame(false);
          }
        }
      },
      loop: true,
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }

    // Simple scoring: increase score over _time while moving
    if (body.velocity.x !== 0 || body.velocity.y !== 0) {
      this.score += Math.round(_delta / 100);
      this.scoreText.setText(`Score: ${this.score}`);
    }

    // Placeholder win condition (reach right edge)
    if (this.player.x > this.scale.width! - 20) {
      this.endGame(true);
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private scoreText!: Phaser.GameObjects.Text;
  private timerText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private timeLeft: number = 60; // seconds
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private endGame(victory: boolean) {
    this.gameOver = true;
    const message = victory ? 'You escaped!' : 'Time up!';
    const color = victory ? '#00ff00' : '#ff0000';
    this.add.text(this.scale.width! / 2, this.scale.height! / 2, message, {
      font: '32px Arial',
      color,
    }).setOrigin(0.5);
    // Stop player movement
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);
  }
}