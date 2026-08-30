// Core gameplay scene: paddle movement, ball physics, scoring, game over.
// Plain ES module (no TS-only syntax) so it runs directly in the browser.
import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
    this.score = 0;
    this.gameOver = false;
    this.paddleSpeed = 420;
    this.ballSpeed = 300;
    this.ballSpeedIncrement = 12;
    this.maxBallSpeed = 720;
  }

  create() {
    const { width, height } = this.scale;

    // --- UI ---
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontFamily: 'monospace',
      fontSize: '24px',
      color: '#ffffff'
    });

    this.gameOverText = this.add
      .text(width / 2, height / 2 - 40, 'GAME OVER', {
        fontFamily: 'monospace',
        fontSize: '52px',
        color: '#ff5555'
      })
      .setOrigin(0.5)
      .setVisible(false);

    this.restartText = this.add
      .text(width / 2, height / 2 + 30, 'Press SPACE or click to restart', {
        fontFamily: 'monospace',
        fontSize: '20px',
        color: '#ffffff'
      })
      .setOrigin(0.5)
      .setVisible(false);

    // --- Paddle (static body) ---
    this.paddle = this.add.rectangle(width / 2, height - 30, 120, 16, 0x00e676);
    this.physics.add.existing(this.paddle, true);

    // --- Ball (dynamic body) ---
    this.ball = this.add.circle(width / 2, height / 2, 10, 0xff5252);
    this.physics.add.existing(this.ball);
    this.ball.body.setCollideWorldBounds(true);
    this.ball.body.setBounce(1, 1);
    this.ball.body.setVelocity(this.ballSpeed, -this.ballSpeed);

    // --- Collision: ball vs paddle ---
    this.physics.add.collider(this.ball, this.paddle, this.onPaddleHit, null, this);

    // --- Input ---
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keys = this.input.keyboard.addKeys('A,D');

    this.input.on('pointermove', (pointer) => {
      if (this.gameOver) return;
      this.paddle.x = Phaser.Math.Clamp(
        pointer.x,
        this.paddle.width / 2,
        width - this.paddle.width / 2
      );
      this.paddle.body.updateFromGameObject();
    });

    this.input.on('pointerdown', () => this.restart());
    this.input.keyboard.on('keydown-SPACE', () => this.restart());
  }

  update(_time, delta) {
    if (this.gameOver) return;

    const { width } = this.scale;
    const dt = delta / 1000;

    // Keyboard / arrow movement
    let move = 0;
    if (this.cursors.left.isDown || this.keys.A.isDown) move -= 1;
    if (this.cursors.right.isDown || this.keys.D.isDown) move += 1;

    if (move !== 0) {
      this.paddle.x += move * this.paddleSpeed * dt;
      this.paddle.x = Phaser.Math.Clamp(
        this.paddle.x,
        this.paddle.width / 2,
        width - this.paddle.width / 2
      );
      this.paddle.body.updateFromGameObject();
    }

    // Lose condition: ball fell below the play field
    if (this.ball.y > this.scale.height + 20) {
      this.endGame();
    }
  }

  onPaddleHit(ball, paddle) {
    this.score += 1;
    this.scoreText.setText(`Score: ${this.score}`);

    // Redirect the ball based on where it struck the paddle, always upward.
    const currentSpeed = Math.hypot(ball.body.velocity.x, ball.body.velocity.y);
    const newSpeed = Math.min(currentSpeed + this.ballSpeedIncrement, this.maxBallSpeed);
    const angle = Phaser.Math.Angle.Between(paddle.x, paddle.y, ball.x, ball.y);
    ball.body.setVelocity(
      Math.cos(angle) * newSpeed,
      Math.abs(Math.sin(angle)) * newSpeed
    );
  }

  endGame() {
    this.gameOver = true;
    this.ball.body.setVelocity(0, 0);
    this.gameOverText.setVisible(true);
    this.restartText.setVisible(true);
  }

  restart() {
    if (!this.gameOver) return;

    this.gameOver = false;
    this.score = 0;
    this.scoreText.setText('Score: 0');
    this.gameOverText.setVisible(false);
    this.restartText.setVisible(false);

    this.ball.setPosition(this.scale.width / 2, this.scale.height / 2);
    this.ball.body.setVelocity(this.ballSpeed, -this.ballSpeed);
  }
}