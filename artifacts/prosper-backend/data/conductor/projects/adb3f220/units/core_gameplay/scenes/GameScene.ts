import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  private paddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Arc;
  private ballVelocity!: Phaser.Math.Vector2;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOver = false;
  private gameOverText!: Phaser.GameObjects.Text;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // No external assets needed; all graphics are generated.
  }

  create(): void {
    const { width, height } = this.scale;

    // Paddle
    this.paddle = this.add.rectangle(width / 2, height - 30, 100, 20, 0x00ff88);
    this.paddle.setDepth(1);

    // Ball
    this.ball = this.add.circle(width / 2, height / 2, 10, 0xff4444);
    this.ball.setDepth(1);

    // Ball velocity
    this.ballVelocity = new Phaser.Math.Vector2(150, -150);

    // Score text
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '24px',
      color: '#ffffff'
    });

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(width / 2, height / 2, 'GAME OVER\nClick to restart', {
      fontSize: '48px',
      color: '#ffffff',
      align: 'center'
    }).setOrigin(0.5).setVisible(false);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Restart on click when game over
    this.input.on('pointerdown', () => {
      if (this.gameOver) {
        this.scene.restart();
      }
    });
  }

  update(time: number, delta: number): void {
    if (this.gameOver) return;

    const { width, height } = this.scale;
    const deltaSec = delta / 1000;

    // Move paddle
    const speed = 300;
    if (this.cursors.left!.isDown) {
      this.paddle.x -= speed * deltaSec;
    } else if (this.cursors.right!.isDown) {
      this.paddle.x += speed * deltaSec;
    }
    // Clamp paddle
    this.paddle.x = Phaser.Math.Clamp(this.paddle.x, this.paddle.width / 2, width - this.paddle.width / 2);

    // Move ball
    this.ball.x += this.ballVelocity.x * deltaSec;
    this.ball.y += this.ballVelocity.y * deltaSec;

    // Wall collisions (left/right/top)
    if (this.ball.x - this.ball.radius <= 0) {
      this.ball.x = this.ball.radius;
      this.ballVelocity.x *= -1;
    } else if (this.ball.x + this.ball.radius >= width) {
      this.ball.x = width - this.ball.radius;
      this.ballVelocity.x *= -1;
    }
    if (this.ball.y - this.ball.radius <= 0) {
      this.ball.y = this.ball.radius;
      this.ballVelocity.y *= -1;
    }

    // Paddle collision
    const ballBottom = this.ball.y + this.ball.radius;
    const paddleTop = this.paddle.y - this.paddle.height / 2;
    if (
      ballBottom >= paddleTop &&
      this.ball.y <= this.paddle.y + this.paddle.height / 2 &&
      this.ball.x >= this.paddle.x - this.paddle.width / 2 &&
      this.ball.x <= this.paddle.x + this.paddle.width / 2 &&
      this.ballVelocity.y > 0
    ) {
      this.ball.y = paddleTop - this.ball.radius;
      this.ballVelocity.y *= -1;
      this.score++;
      this.scoreText.setText(`Score: ${this.score}`);
    }

    // Ball falls below screen -> game over
    if (this.ball.y - this.ball.radius > height) {
      this.gameOver = true;
      this.gameOverText.setVisible(true);
    }
  }
}