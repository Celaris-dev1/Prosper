import Phaser from 'phaser';
import HUD from '../ui/HUD.js';

export default class GameScene extends Phaser.Scene {
  private paddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Arc;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private gameOver = false;
  private hud!: HUD;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // Generate textures programmatically to avoid external assets
    this.createTextures();
  }

  create(): void {
    // Paddle
    this.paddle = this.add.rectangle(400, 570, 100, 20, 0x00ff88);
    this.physics.add.existing(this.paddle, true); // static body

    // Ball
    this.ball = this.add.circle(400, 300, 10, 0xffaa00);
    this.physics.add.existing(this.ball);
    const ballBody = this.ball.body as Phaser.Physics.Arcade.Body;
    ballBody.setCollideWorldBounds(true);
    ballBody.setBounce(1, 1);
    ballBody.setVelocity(200, 200);

    // Collision between ball and paddle
    this.physics.add.collider(this.ball, this.paddle, this.onBallPaddleCollision, undefined, this);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // HUD
    this.hud = new HUD(this);
    this.hud.updateScore(this.score);

    // Game over text (hidden initially)
    this.hud.showGameOver(false);
  }

  update(): void {
    if (this.gameOver) return;

    // Move paddle
    const speed = 300;
    const paddleBody = this.paddle.body as Phaser.Physics.Arcade.StaticBody;
    if (this.cursors.left!.isDown) {
      paddleBody.x -= speed * this.game.loop.delta / 1000;
    } else if (this.cursors.right!.isDown) {
      paddleBody.x += speed * this.game.loop.delta / 1000;
    }
    // Clamp paddle within world bounds
    paddleBody.x = Phaser.Math.Clamp(paddleBody.x, this.paddle.width / 2, this.scale.width - this.paddle.width / 2);

    // Check if ball fell below screen
    const ballBody = this.ball.body as Phaser.Physics.Arcade.Body;
    if (ballBody.y > this.scale.height + 20) {
      this.endGame();
    }
  }

  private onBallPaddleCollision(): void {
    this.score++;
    this.hud.updateScore(this.score);
  }

  private endGame(): void {
    this.gameOver = true;
    this.hud.showGameOver(true);
    this.physics.pause();
  }

  private createTextures(): void {
    // No external assets needed; textures are generated via graphics
    // (Phaser can use shapes directly, so this is a no-op placeholder)
    // Kept for clarity and to satisfy preload requirement.
  }
}