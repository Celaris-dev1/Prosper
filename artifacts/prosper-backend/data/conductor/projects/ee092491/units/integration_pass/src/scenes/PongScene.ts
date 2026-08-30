import Phaser from 'phaser';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Create paddles
    this.leftPaddle = this.add.rectangle(30, this.cameras.main.height / 2, 20, 100, 0xffffff);
    this.rightPaddle = this.add.rectangle(this.cameras.main.width - 30, this.cameras.main.height / 2, 20, 100, 0xffffff);

    // Create ball
    this.ball = this.add.rectangle(this.cameras.main.width / 2, this.cameras.main.height / 2, 15, 15, 0xffffff);

    // Score text
    this.leftScoreText = this.add.text(this.cameras.main.width / 4, 20, '0', { fontSize: '32px', color: '#ffffff' });
    this.rightScoreText = this.add.text((3 * this.cameras.main.width) / 4, 20, '0', { fontSize: '32px', color: '#ffffff' });

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keyW = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.keyUp = this.cursors.up;
    this.keyDown = this.cursors.down;

    // Initialize ball velocity
    this.resetBall();
  }

  update(_time: number, _delta: number) {
    // Move paddles
    const deltaSeconds = delta / 1000;
    if (this.keyW.isDown) {
      this.leftPaddle.y -= this.paddleSpeed * deltaSeconds;
    }
    if (this.keyS.isDown) {
      this.leftPaddle.y += this.paddleSpeed * deltaSeconds;
    }
    if (this.keyUp.isDown) {
      this.rightPaddle.y -= this.paddleSpeed * deltaSeconds;
    }
    if (this.keyDown.isDown) {
      this.rightPaddle.y += this.paddleSpeed * deltaSeconds;
    }

    // Clamp paddles within screen
    const halfPaddleHeight = this.leftPaddle.height / 2;
    this.leftPaddle.y = Phaser.Math.Clamp(this.leftPaddle.y, halfPaddleHeight, this.cameras.main.height - halfPaddleHeight);
    this.rightPaddle.y = Phaser.Math.Clamp(this.rightPaddle.y, halfPaddleHeight, this.cameras.main.height - halfPaddleHeight);

    // Move ball
    this.ball.x += this.ballVelocity.x * deltaSeconds;
    this.ball.y += this.ballVelocity.y * deltaSeconds;

    // Bounce off top and bottom
    if (this.ball.y <= this.ball.height / 2 || this.ball.y >= this.cameras.main.height - this.ball.height / 2) {
      this.ballVelocity.y *= -1;
    }

    // Check paddle collisions
    const ballHalf = this.ball.width / 2;
    const paddleHalfWidth = this.leftPaddle.width / 2;
    const paddleHalfHeight = this.leftPaddle.height / 2;

    // Left paddle collision
    if (
      this.ball.x - ballHalf <= this.leftPaddle.x + paddleHalfWidth &&
      this.ball.x + ballHalf >= this.leftPaddle.x - paddleHalfWidth &&
      this.ball.y >= this.leftPaddle.y - paddleHalfHeight &&
      this.ball.y <= this.leftPaddle.y + paddleHalfHeight
    ) {
      this.ballVelocity.x = Math.abs(this.ballVelocity.x);
      // Adjust y velocity based on hit position
      const hitPos = (this.ball.y - this.leftPaddle.y) / paddleHalfHeight; // -1 to 1
      this.ballVelocity.y = hitPos * this.ballSpeed;
    }

    // Right paddle collision
    if (
      this.ball.x + ballHalf >= this.rightPaddle.x - paddleHalfWidth &&
      this.ball.x - ballHalf <= this.rightPaddle.x + paddleHalfWidth &&
      this.ball.y >= this.rightPaddle.y - paddleHalfHeight &&
      this.ball.y <= this.rightPaddle.y + paddleHalfHeight
    ) {
      this.ballVelocity.x = -Math.abs(this.ballVelocity.x);
      const hitPos = (this.ball.y - this.rightPaddle.y) / paddleHalfHeight;
      this.ballVelocity.y = hitPos * this.ballSpeed;
    }

    // Scoring: ball passes left or right edge
    if (this.ball.x < 0) {
      this.rightScore++;
      this.rightScoreText.setText(this.rightScore.toString());
      this.resetBall();
    } else if (this.ball.x > this.cameras.main.width) {
      this.leftScore++;
      this.leftScoreText.setText(this.leftScore.toString());
      this.resetBall();
    }
  }

  private leftPaddle!: Phaser.GameObjects.Rectangle;
  private rightPaddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Rectangle;
  private leftScoreText!: Phaser.GameObjects.Text;
  private rightScoreText!: Phaser.GameObjects.Text;
  private leftScore = 0;
  private rightScore = 0;
  private ballVelocity = { x: 200, y: 150 };
  private ballSpeed = 300;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private keyW!: Phaser.Input.Keyboard.Key;
  private keyS!: Phaser.Input.Keyboard.Key;
  private keyUp!: Phaser.Input.Keyboard.Key;
  private keyDown!: Phaser.Input.Keyboard.Key;
  private paddleSpeed = 300;

  constructor() {
    super('PongScene');
  }

  

  

  

  private resetBall() {
    this.ball.setPosition(this.cameras.main.width / 2, this.cameras.main.height / 2);
    // Randomize direction
    const angle = Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4);
    const direction = Math.random() < 0.5 ? -1 : 1;
    this.ballVelocity.x = direction * this.ballSpeed * Math.cos(angle);
    this.ballVelocity.y = this.ballSpeed * Math.sin(angle);
  }
}