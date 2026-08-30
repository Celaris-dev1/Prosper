import Phaser from 'phaser';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Constants
    this.BALL_SPEED = 300;
    this.PADDLE_SPEED = 300;
    this.WIN_SCORE = 10;

    // Game state
    this.scoreLeft = 0;
    this.scoreRight = 0;
    this.gameOver = false;

    // Create ball (a small rectangle)
    this.ball = this.add.rectangle(400, 300, 10, 10, 0xffffff);
    this.ballVelocity = { x: this.BALL_SPEED, y: 0 };

    // Create paddles
    this.leftPaddle = this.add.rectangle(30, 300, 10, 80, 0xffffff);
    this.rightPaddle = this.add.rectangle(770, 300, 10, 80, 0xffffff);

    // Score text
    this.scoreText = this.add.text(400, 20, '0 : 0', { fontSize: '32px', fill: '#fff' }).setOrigin(0.5);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keyW = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);

    // Reset ball to center
    this.resetBall();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Move left paddle (W/S)
    if (this.keyW.isDown) {
      this.leftPaddle.y -= this.PADDLE_SPEED * delta / 1000;
    }
    if (this.keyS.isDown) {
      this.leftPaddle.y += this.PADDLE_SPEED * delta / 1000;
    }

    // Move right paddle (Up/Down)
    if (this.cursors.up.isDown) {
      this.rightPaddle.y -= this.PADDLE_SPEED * delta / 1000;
    }
    if (this.cursors.down.isDown) {
      this.rightPaddle.y += this.PADDLE_SPEED * delta / 1000;
    }

    // Clamp paddles within canvas
    this.leftPaddle.y = Phaser.Math.Clamp(this.leftPaddle.y, 40, 560);
    this.rightPaddle.y = Phaser.Math.Clamp(this.rightPaddle.y, 40, 560);

    // Move ball
    this.ball.x += this.ballVelocity.x * delta / 1000;
    this.ball.y += this.ballVelocity.y * delta / 1000;

    // Bounce off top/bottom
    if (this.ball.y <= 5 || this.ball.y >= 595) {
      this.ballVelocity.y *= -1;
      this.ball.y = Phaser.Math.Clamp(this.ball.y, 5, 595);
    }

    // Bounce off left paddle
    if (this.ball.x <= this.leftPaddle.x + 10 &&
        this.ball.y >= this.leftPaddle.y - 40 &&
        this.ball.y <= this.leftPaddle.y + 40) {
      this.ballVelocity.x = Math.abs(this.ballVelocity.x);
      this.ball.x = this.leftPaddle.x + 10;
      // Add a little random vertical variation
      this.ballVelocity.y = (Math.random() - 0.5) * 100;
    }

    // Bounce off right paddle
    if (this.ball.x >= this.rightPaddle.x - 10 &&
        this.ball.y >= this.rightPaddle.y - 40 &&
        this.ball.y <= this.rightPaddle.y + 40) {
      this.ballVelocity.x = -Math.abs(this.ballVelocity.x);
      this.ball.x = this.rightPaddle.x - 10;
      this.ballVelocity.y = (Math.random() - 0.5) * 100;
    }

    // Scoring
    if (this.ball.x < 0) {
      this.scoreRight++;
      this.updateScore();
      this.resetBall();
    } else if (this.ball.x > 800) {
      this.scoreLeft++;
      this.updateScore();
      this.resetBall();
    }

    // Check win condition
    if (this.scoreLeft >= this.WIN_SCORE || this.scoreRight >= this.WIN_SCORE) {
      this.gameOver = true;
      const winner = this.scoreLeft > this.scoreRight ? 'Left' : 'Right';
      this.scoreText.setText(`${winner} Player Wins!`);
    }
  }

  constructor() {
    super('PongScene');
  }

  

  

  

  resetBall() {
    this.ball.x = 400;
    this.ball.y = 300;
    // Random direction
    const angle = (Math.random() * Math.PI / 2) - Math.PI / 4; // between -45 and 45 degrees
    this.ballVelocity.x = this.BALL_SPEED * (Math.random() < 0.5 ? -1 : 1);
    this.ballVelocity.y = this.BALL_SPEED * Math.sin(angle);
  }

  updateScore() {
    this.scoreText.setText(`${this.scoreLeft} : ${this.scoreRight}`);
  }
}