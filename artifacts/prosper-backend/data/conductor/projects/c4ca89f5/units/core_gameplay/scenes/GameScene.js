import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  create() {
    // Game dimensions
    this.gameWidth = this.scale.width;
    this.gameHeight = this.scale.height;

    // Paddle
    this.paddleWidth = 100;
    this.paddleHeight = 20;
    this.paddle = this.add.rectangle(
      this.gameWidth / 2,
      this.gameHeight - 30,
      this.paddleWidth,
      this.paddleHeight,
      0x00ffcc
    );
    this.paddle.setOrigin(0.5, 0.5);

    // Ball
    this.ballRadius = 10;
    this.ball = this.add.circle(
      this.gameWidth / 2,
      this.gameHeight / 2,
      this.ballRadius,
      0xff6b6b
    );
    this.ballSpeed = 300;
    this.ballVelocity = new Phaser.Math.Vector2(
      this.ballSpeed * (Math.random() > 0.5 ? 1 : -1),
      -this.ballSpeed
    );

    // Score
    this.score = 0;
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '24px',
      fill: '#fff'
    });

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(
      this.gameWidth / 2,
      this.gameHeight / 2,
      'GAME OVER\nClick to restart',
      {
        fontSize: '48px',
        fill: '#fff',
        align: 'center'
      }
    ).setOrigin(0.5).setVisible(false);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.input.on('pointermove', (pointer) => {
      if (!this.isGameOver) {
        this.paddle.x = Phaser.Math.Clamp(pointer.x, this.paddleWidth / 2, this.gameWidth - this.paddleWidth / 2);
      }
    });
    this.input.on('pointerdown', () => {
      if (this.isGameOver) {
        this.restartGame();
      }
    });

    this.isGameOver = false;
  }

  update(time, delta) {
    if (this.isGameOver) return;

    // Move paddle with keyboard
    const speed = 400;
    if (this.cursors.left.isDown) {
      this.paddle.x -= speed * (delta / 1000);
    } else if (this.cursors.right.isDown) {
      this.paddle.x += speed * (delta / 1000);
    }
    this.paddle.x = Phaser.Math.Clamp(this.paddle.x, this.paddleWidth / 2, this.gameWidth - this.paddleWidth / 2);

    // Move ball
    this.ball.x += this.ballVelocity.x * (delta / 1000);
    this.ball.y += this.ballVelocity.y * (delta / 1000);

    // Wall collisions (left/right/top)
    if (this.ball.x - this.ballRadius <= 0) {
      this.ball.x = this.ballRadius;
      this.ballVelocity.x *= -1;
    } else if (this.ball.x + this.ballRadius >= this.gameWidth) {
      this.ball.x = this.gameWidth - this.ballRadius;
      this.ballVelocity.x *= -1;
    }
    if (this.ball.y - this.ballRadius <= 0) {
      this.ball.y = this.ballRadius;
      this.ballVelocity.y *= -1;
    }

    // Paddle collision
    const paddleTop = this.paddle.y - this.paddleHeight / 2;
    const paddleLeft = this.paddle.x - this.paddleWidth / 2;
    const paddleRight = this.paddle.x + this.paddleWidth / 2;
    if (
      this.ball.y + this.ballRadius >= paddleTop &&
      this.ball.y + this.ballRadius <= paddleTop + 10 &&
      this.ball.x >= paddleLeft &&
      this.ball.x <= paddleRight &&
      this.ballVelocity.y > 0
    ) {
      this.ball.y = paddleTop - this.ballRadius;
      this.ballVelocity.y *= -1;
      // Add slight angle based on hit position
      const hitPos = (this.ball.x - this.paddle.x) / (this.paddleWidth / 2);
      this.ballVelocity.x = hitPos * this.ballSpeed;
      // Keep speed constant
      const magnitude = Math.sqrt(this.ballVelocity.x ** 2 + this.ballVelocity.y ** 2);
      this.ballVelocity.x = (this.ballVelocity.x / magnitude) * this.ballSpeed;
      this.ballVelocity.y = (this.ballVelocity.y / magnitude) * this.ballSpeed;
      this.score++;
      this.scoreText.setText(`Score: ${this.score}`);
    }

    // Game over condition
    if (this.ball.y - this.ballRadius > this.gameHeight) {
      this.isGameOver = true;
      this.gameOverText.setVisible(true);
    }
  }

  restartGame() {
    this.score = 0;
    this.scoreText.setText('Score: 0');
    this.ball.setPosition(this.gameWidth / 2, this.gameHeight / 2);
    this.ballVelocity.set(
      this.ballSpeed * (Math.random() > 0.5 ? 1 : -1),
      -this.ballSpeed
    );
    this.gameOverText.setVisible(false);
    this.isGameOver = false;
  }
}