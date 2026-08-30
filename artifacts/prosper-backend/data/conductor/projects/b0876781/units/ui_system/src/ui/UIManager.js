import Phaser from 'phaser';

export class UIManager extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Game dimensions
    this.gameWidth = this.scale.width;
    this.gameHeight = this.scale.height;

    // Paddles
    this.paddleWidth = 20;
    this.paddleHeight = 100;
    this.paddleSpeed = 300;

    // Left paddle (player 1)
    this.leftPaddle = this.add.rectangle(
      30,
      this.gameHeight / 2,
      this.paddleWidth,
      this.paddleHeight,
      0xffffff
    );
    this.leftPaddle.setOrigin(0.5, 0.5);

    // Right paddle (player 2)
    this.rightPaddle = this.add.rectangle(
      this.gameWidth - 30,
      this.gameHeight / 2,
      this.paddleWidth,
      this.paddleHeight,
      0xffffff
    );
    this.rightPaddle.setOrigin(0.5, 0.5);

    // Ball
    this.ball = this.add.rectangle(
      this.gameWidth / 2,
      this.gameHeight / 2,
      16,
      16,
      0xffffff
    );
    this.ball.setOrigin(0.5, 0.5);

    // Ball physics
    this.physics.add.existing(this.ball);
    this.ball.body.setCollideWorldBounds(false);
    this.ballSpeed = 300;
    this.resetBall();

    // Paddle physics (static bodies for collision)
    this.physics.add.existing(this.leftPaddle, true);
    this.physics.add.existing(this.rightPaddle, true);

    // Collision between ball and paddles
    this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, null, this);
    this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, null, this);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keyW = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.keyUp = this.cursors.up;
    this.keyDown = this.cursors.down;

    // Score
    this.leftScore = 0;
    this.rightScore = 0;
    this.scoreText = this.add.text(
      this.gameWidth / 2,
      30,
      '0 : 0',
      { fontFamily: 'Arial', fontSize: '32px', color: '#ffffff' }
    ).setOrigin(0.5, 0.5);

    // Game over flag
    this.gameOver = false;
    this.winScore = 10;

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(
      this.gameWidth / 2,
      this.gameHeight / 2,
      '',
      { fontFamily: 'Arial', fontSize: '48px', color: '#ff0000' }
    ).setOrigin(0.5, 0.5).setVisible(false);

    // Restart instruction
    this.restartText = this.add.text(
      this.gameWidth / 2,
      this.gameHeight / 2 + 60,
      'Click to restart',
      { fontFamily: 'Arial', fontSize: '24px', color: '#ffffff' }
    ).setOrigin(0.5, 0.5).setVisible(false);

    // Click to restart
    this.input.on('pointerdown', () => {
      if (this.gameOver) {
        this.scene.restart();
      }
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Move left paddle (W/S)
    if (this.keyW.isDown) {
      this.leftPaddle.y -= this.paddleSpeed * delta / 1000;
    } else if (this.keyS.isDown) {
      this.leftPaddle.y += this.paddleSpeed * delta / 1000;
    }

    // Move right paddle (Up/Down)
    if (this.keyUp.isDown) {
      this.rightPaddle.y -= this.paddleSpeed * delta / 1000;
    } else if (this.keyDown.isDown) {
      this.rightPaddle.y += this.paddleSpeed * delta / 1000;
    }

    // Clamp paddles to screen
    this.leftPaddle.y = Phaser.Math.Clamp(this.leftPaddle.y, this.paddleHeight / 2, this.gameHeight - this.paddleHeight / 2);
    this.rightPaddle.y = Phaser.Math.Clamp(this.rightPaddle.y, this.paddleHeight / 2, this.gameHeight - this.paddleHeight / 2);

    // Ball wall bounce (top/bottom)
    if (this.ball.y <= this.ball.displayHeight / 2) {
      this.ball.y = this.ball.displayHeight / 2;
      this.ball.body.velocity.y *= -1;
    } else if (this.ball.y >= this.gameHeight - this.ball.displayHeight / 2) {
      this.ball.y = this.gameHeight - this.ball.displayHeight / 2;
      this.ball.body.velocity.y *= -1;
    }

    // Ball out of bounds (left/right) -> score
    if (this.ball.x < 0) {
      this.rightScore++;
      this.updateScore();
      this.resetBall();
    } else if (this.ball.x > this.gameWidth) {
      this.leftScore++;
      this.updateScore();
      this.resetBall();
    }

    // Check win condition
    if (this.leftScore >= this.winScore || this.rightScore >= this.winScore) {
      this.gameOver = true;
      this.ball.body.setVelocity(0, 0);
      this.gameOverText.setText(
        this.leftScore >= this.winScore ? 'Player 1 Wins!' : 'Player 2 Wins!'
      ).setVisible(true);
      this.restartText.setVisible(true);
    }
  }

  constructor() {
    super('UIManager');
  }

  

  

  

  resetBall() {
    this.ball.setPosition(this.gameWidth / 2, this.gameHeight / 2);
    const angle = Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4);
    const direction = Math.random() < 0.5 ? -1 : 1;
    this.ball.body.setVelocity(
      direction * this.ballSpeed * Math.cos(angle),
      this.ballSpeed * Math.sin(angle)
    );
  }

  hitPaddle(ball, paddle) {
    // Adjust ball velocity based on where it hits the paddle
    const relativeIntersect = (ball.y - paddle.y) / (paddle.displayHeight / 2);
    const angle = relativeIntersect * (Math.PI / 3); // max 60 degrees
    const direction = ball.x < paddle.x ? -1 : 1;
    ball.body.setVelocity(
      direction * this.ballSpeed * Math.cos(angle),
      this.ballSpeed * Math.sin(angle)
    );
  }

  updateScore() {
    this.scoreText.setText(`${this.leftScore} : ${this.rightScore}`);
  }
}