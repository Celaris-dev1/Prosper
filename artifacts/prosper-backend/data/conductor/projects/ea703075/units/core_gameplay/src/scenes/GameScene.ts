import * as Phaser from 'phaser';

const PADDLE_WIDTH = 120;
const PADDLE_HEIGHT = 16;
const PADDLE_Y = 560;
const BALL_RADIUS = 8;
const BALL_SPEED = 300;
const BRICK_ROWS = 5;
const BRICK_COLS = 10;
const BRICK_WIDTH = 64;
const BRICK_HEIGHT = 24;
const BRICK_PADDING = 4;
const BRICK_OFFSET_TOP = 60;
const BRICK_OFFSET_LEFT = 40;
const MAX_LIVES = 3;

export default class GameScene extends Phaser.Scene {
  private paddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Arc;
  private bricks!: Phaser.Physics.Arcade.StaticGroup;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private messageText!: Phaser.GameObjects.Text;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private lives = MAX_LIVES;
  private gameOver = false;
  private win = false;

  constructor() {
    super('GameScene');
  }

  create(): void {
    // Paddle
    this.paddle = this.add.rectangle(
      this.scale.width / 2,
      PADDLE_Y,
      PADDLE_WIDTH,
      PADDLE_HEIGHT,
      0x00d4ff
    );
    this.physics.add.existing(this.paddle, true);
    (this.paddle.body as Phaser.Physics.Arcade.StaticBody).setSize(PADDLE_WIDTH, PADDLE_HEIGHT);

    // Ball
    this.ball = this.add.circle(
      this.scale.width / 2,
      PADDLE_Y - BALL_RADIUS - 10,
      BALL_RADIUS,
      0xff6b6b
    );
    this.physics.add.existing(this.ball);
    const ballBody = this.ball.body as Phaser.Physics.Arcade.Body;
    ballBody.setCollideWorldBounds(true);
    ballBody.setBounce(1, 1);
    ballBody.setVelocity(BALL_SPEED, -BALL_SPEED);

    // Bricks
    this.bricks = this.physics.add.staticGroup();
    for (let row = 0; row < BRICK_ROWS; row++) {
      for (let col = 0; col < BRICK_COLS; col++) {
        const x = BRICK_OFFSET_LEFT + col * (BRICK_WIDTH + BRICK_PADDING) + BRICK_WIDTH / 2;
        const y = BRICK_OFFSET_TOP + row * (BRICK_HEIGHT + BRICK_PADDING) + BRICK_HEIGHT / 2;
        const brick = this.add.rectangle(x, y, BRICK_WIDTH, BRICK_HEIGHT, 0x4ecdc4);
        this.bricks.add(brick);
      }
    }

    // Text
    this.scoreText = this.add.text(16, 16, `Score: 0`, {
      fontFamily: 'Arial',
      fontSize: '20px',
      color: '#ffffff'
    });
    this.livesText = this.add.text(this.scale.width - 120, 16, `Lives: ${this.lives}`, {
      fontFamily: 'Arial',
      fontSize: '20px',
      color: '#ffffff'
    });
    this.messageText = this.add.text(this.scale.width / 2, this.scale.height / 2, '', {
      fontFamily: 'Arial',
      fontSize: '32px',
      color: '#ffffff'
    }).setOrigin(0.5).setVisible(false);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Collisions
    this.physics.add.collider(this.ball, this.paddle, this.ballPaddleCollision as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback);
    this.physics.add.collider(this.ball, this.bricks, this.ballBrickCollision as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback);
  }

  update(): void {
    if (this.gameOver || this.win) {
      if (Phaser.Input.Keyboard.JustDown(this.cursors.space)) {
        this.scene.restart();
      }
      return;
    }

    // Move paddle
    const paddleBody = this.paddle.body as Phaser.Physics.Arcade.StaticBody;
    if (this.cursors.left.isDown) {
      paddleBody.x -= 5;
    } else if (this.cursors.right.isDown) {
      paddleBody.x += 5;
    }
    paddleBody.x = Phaser.Math.Clamp(paddleBody.x, PADDLE_WIDTH / 2, this.scale.width - PADDLE_WIDTH / 2);
    this.paddle.x = paddleBody.x;

    // Ball out of bounds
    if (this.ball.y > this.scale.height + BALL_RADIUS) {
      this.lives--;
      this.livesText.setText(`Lives: ${this.lives}`);
      if (this.lives <= 0) {
        this.endGame(false);
      } else {
        this.resetBall();
      }
    }
  }

  private ballPaddleCollision(
    ball: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile,
    paddle: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile
  ): void {
    const ballBody = (ball as Phaser.GameObjects.Arc).body as Phaser.Physics.Arcade.Body;
    const paddleObj = paddle as Phaser.GameObjects.Rectangle;
    const hitPos = (ballBody.x - paddleObj.x) / (PADDLE_WIDTH / 2);
    const angle = hitPos * (Math.PI / 3); // max 60 degrees
    const speed = Math.sqrt(ballBody.velocity.x ** 2 + ballBody.velocity.y ** 2);
    ballBody.setVelocity(Math.cos(angle) * speed, -Math.abs(Math.sin(angle)) * speed);
  }

  private ballBrickCollision(
    ball: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile,
    brick: Phaser.Types.Physics.Arcade.GameObjectWithBody | Phaser.Tilemaps.Tile
  ): void {
    const brickObj = brick as Phaser.GameObjects.Rectangle;
    brickObj.destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);

    if (this.bricks.countActive() === 0) {
      this.endGame(true);
    }
  }

  private resetBall(): void {
    const ballBody = this.ball.body as Phaser.Physics.Arcade.Body;
    this.ball.setPosition(this.scale.width / 2, PADDLE_Y - BALL_RADIUS - 10);
    ballBody.setVelocity(BALL_SPEED, -BALL_SPEED);
  }

  private endGame(won: boolean): void {
    this.gameOver = true;
    this.win = won;
    this.messageText.setText(won ? 'You Win! Press SPACE to restart' : 'Game Over! Press SPACE to restart');
    this.messageText.setVisible(true);
    this.physics.pause();
  }
}