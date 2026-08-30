import Phaser from 'phaser';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Set world bounds
    this.physics.world.setBounds(0, 0, this.game.config.width as number, this.game.config.height as number);

    // Create paddles
    this.leftPaddle = this.physics.add.sprite(50, this.game.config.height as number / 2, 'paddle')
      .setOrigin(0.5)
      .setDisplaySize(20, 100)
      .setImmovable(true)
      .setCollideWorldBounds(true);
    this.leftPaddle.body!.bounce.y = 0; // Prevent paddle from bouncing

    this.rightPaddle = this.physics.add.sprite(this.game.config.width as number - 50, this.game.config.height as number / 2, 'paddle')
      .setOrigin(0.5)
      .setDisplaySize(20, 100)
      .setImmovable(true)
      .setCollideWorldBounds(true);
    this.rightPaddle.body!.bounce.y = 0; // Prevent paddle from bouncing

    // Create ball
    this.ball = this.physics.add.sprite(this.game.config.width as number / 2, this.game.config.height as number / 2, 'ball')
      .setOrigin(0.5)
      .setDisplaySize(20, 20)
      .setBounce(1, 1) // Perfect bounce
      .setCollideWorldBounds(true); // Collide with top and bottom walls

    // Add colliders
    this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);

    // Score text
    this.leftScoreText = this.add.text(this.game.config.width as number / 4, 50, '0', { fontSize: '48px', color: '#ffffff' }).setOrigin(0.5);
    this.rightScoreText = this.add.text(this.game.config.width as number * 3 / 4, 50, '0', { fontSize: '48px', color: '#ffffff' }).setOrigin(0.5);

    // Input keys
    this.leftPaddleKeys = this.input.keyboard!.addKeys({
      w: Phaser.Input.Keyboard.KeyCodes.W,
      s: Phaser.Input.Keyboard.KeyCodes.S
    }) as { w: Phaser.Input.Keyboard.Key, s: Phaser.Input.Keyboard.Key };

    this.rightPaddleKeys = this.input.keyboard!.createCursorKeys() as { up: Phaser.Input.Keyboard.Key, down: Phaser.Input.Keyboard.Key };

    // Initial ball serve
    this.serveBall();
  }

  update(_time: number, _delta: number) {
    // Left paddle movement
    if (this.leftPaddleKeys.w.isDown) {
      this.leftPaddle.setVelocityY(-this.PADDLE_SPEED);
    } else if (this.leftPaddleKeys.s.isDown) {
      this.leftPaddle.setVelocityY(this.PADDLE_SPEED);
    } else {
      this.leftPaddle.setVelocityY(0);
    }

    // Right paddle movement
    if (this.rightPaddleKeys.up.isDown) {
      this.rightPaddle.setVelocityY(-this.PADDLE_SPEED);
    } else if (this.rightPaddleKeys.down.isDown) {
      this.rightPaddle.setVelocityY(this.PADDLE_SPEED);
    } else {
      this.rightPaddle.setVelocityY(0);
    }

    // Check for scoring
    if (this.ball.x < 0) {
      this.rightScore++;
      this.rightScoreText.setText(this.rightScore.toString());
      this.resetBall();
    } else if (this.ball.x > this.game.config.width as number) {
      this.leftScore++;
      this.leftScoreText.setText(this.leftScore.toString());
      this.resetBall();
    }
  }

  private ball!: Phaser.Physics.Arcade.Sprite;
  private leftPaddle!: Phaser.Physics.Arcade.Sprite;
  private rightPaddle!: Phaser.Physics.Arcade.Sprite;
  private leftScoreText!: Phaser.GameObjects.Text;
  private rightScoreText!: Phaser.GameObjects.Text;
  private leftScore: number = 0;
  private rightScore: number = 0;

  private leftPaddleKeys!: { w: Phaser.Input.Keyboard.Key, s: Phaser.Input.Keyboard.Key };
  private rightPaddleKeys!: { up: Phaser.Input.Keyboard.Key, down: Phaser.Input.Keyboard.Key };

  private readonly PADDLE_SPEED: number = 300;
  private readonly BALL_SPEED: number = 300;

  constructor() {
    super('PongScene');
  }

  

  

  

  private serveBall(): void {
    this.ball.setPosition(this.game.config.width as number / 2, this.game.config.height as number / 2);
    this.ball.setVelocity(0);

    // Random initial direction
    const xVelocity = (Math.random() > 0.5 ? 1 : -1) * this.BALL_SPEED;
    const yVelocity = (Math.random() * 2 - 1) * this.BALL_SPEED; // Between -BALL_SPEED and BALL_SPEED

    this.ball.setVelocity(xVelocity, yVelocity);
  }

  private resetBall(): void {
    this.ball.setVelocity(0);
    this.ball.setPosition(this.game.config.width as number / 2, this.game.config.height as number / 2);
    this.time.delayedCall(1000, this.serveBall, [], this); // Delay before serving again
  }

  private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite): void {
    // Calculate angle based on where the ball hit the paddle
    const diff = ball.y - paddle.y;
    let newYVelocity = diff * 5; // Adjust multiplier for desired angle change

    // Ensure ball speed remains consistent after hitting paddle
    const currentSpeed = Math.sqrt(ball.body!.velocity.x * ball.body!.velocity.x + ball.body!.velocity.y * ball.body!.velocity.y);
    const newXVelocity = (ball.body!.velocity.x > 0 ? -1 : 1) * Math.sqrt(this.BALL_SPEED * this.BALL_SPEED - newYVelocity * newYVelocity);

    ball.setVelocity(newXVelocity, newYVelocity);
  }
}