import Phaser from 'phaser';

const GAME_WIDTH = 800;
const GAME_HEIGHT = 600;
const PADDLE_WIDTH = 20;
const PADDLE_HEIGHT = 100;
const BALL_SIZE = 20;
const PADDLE_SPEED = 300; // Pixels per second
const BALL_INITIAL_SPEED = 300; // Pixels per second
const SCORE_TEXT_STYLE = { fontSize: '32px', fill: '#FFF', fontFamily: 'Arial' };

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Set up world bounds for physics. Ball will pass through left/right for scoring.
    this.physics.world.setBounds(0, 0, GAME_WIDTH, GAME_HEIGHT);

    // Create paddles
    this.leftPaddle = this.physics.add.existing(
      this.add.rectangle(PADDLE_WIDTH / 2 + 20, GAME_HEIGHT / 2, PADDLE_WIDTH, PADDLE_HEIGHT, 0xFFFFFF)
    ) as Phaser.Physics.Arcade.Sprite;
    this.leftPaddle.setImmovable(true) // Paddles don't move when hit
                    .setCollideWorldBounds(true); // Paddles stay within top/bottom bounds

    this.rightPaddle = this.physics.add.existing(
      this.add.rectangle(GAME_WIDTH - PADDLE_WIDTH / 2 - 20, GAME_HEIGHT / 2, PADDLE_WIDTH, PADDLE_HEIGHT, 0xFFFFFF)
    ) as Phaser.Physics.Arcade.Sprite;
    this.rightPaddle.setImmovable(true)
                     .setCollideWorldBounds(true);

    // Create ball
    this.ball = this.physics.add.existing(
      this.add.circle(GAME_WIDTH / 2, GAME_HEIGHT / 2, BALL_SIZE / 2, 0xFFFFFF)
    ) as Phaser.Physics.Arcade.Sprite;
    this.ball.setBounce(1, 1); // Full bounce (elastic collision)
    this.ball.setCollideWorldBounds(false); // Ball can go out of left/right bounds for scoring
    this.ball.setDrag(0); // No drag to maintain speed

    // Create invisible top and bottom walls for the ball to bounce off
    const topWall = this.physics.add.existing(
      this.add.rectangle(GAME_WIDTH / 2, 0, GAME_WIDTH, 10, 0x000000, 0) // Invisible, thin rectangle
    ) as Phaser.Physics.Arcade.Sprite;
    topWall.setImmovable(true);
    topWall.body!.setAllowGravity(false); // Ensure it doesn't fall

    const bottomWall = this.physics.add.existing(
      this.add.rectangle(GAME_WIDTH / 2, GAME_HEIGHT, GAME_WIDTH, 10, 0x000000, 0) // Invisible, thin rectangle
    ) as Phaser.Physics.Arcade.Sprite;
    bottomWall.setImmovable(true);
    bottomWall.body!.setAllowGravity(false);

    // Add colliders for ball with paddles and walls
    this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, topWall);
    this.physics.add.collider(this.ball, bottomWall);

    // Create score text
    this.leftScoreText = this.add.text(GAME_WIDTH / 4, 16, '0', SCORE_TEXT_STYLE).setOrigin(0.5);
    this.rightScoreText = this.add.text(GAME_WIDTH * 3 / 4, 16, '0', SCORE_TEXT_STYLE).setOrigin(0.5);

    // Input keys for paddles
    this.cursors = this.input.keyboard!.createCursorKeys(); // Up/Down for right paddle
    this.wsKeys = { // W/S for left paddle
      W: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W),
      S: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S),
    };

    // Initial ball serve
    this.serveBall();
  }

  update(_time: number, _delta: number) {
    // Left paddle movement (W/S keys)
    if (this.wsKeys.W.isDown) {
      this.leftPaddle.setVelocityY(-PADDLE_SPEED);
    } else if (this.wsKeys.S.isDown) {
      this.leftPaddle.setVelocityY(PADDLE_SPEED);
    } else {
      this.leftPaddle.setVelocityY(0);
    }

    // Right paddle movement (Up/Down arrow keys)
    if (this.cursors.up.isDown) {
      this.rightPaddle.setVelocityY(-PADDLE_SPEED);
    } else if (this.cursors.down.isDown) {
      this.rightPaddle.setVelocityY(PADDLE_SPEED);
    } else {
      this.rightPaddle.setVelocityY(0);
    }

    // Scoring logic: check if ball has gone past the left or right edge
    if (this.ball.x < 0) {
      this.rightScore++;
      this.rightScoreText.setText(this.rightScore.toString());
      this.serveBall(1); // Serve to the right player (ball moves right)
    } else if (this.ball.x > GAME_WIDTH) {
      this.leftScore++;
      this.leftScoreText.setText(this.leftScore.toString());
      this.serveBall(-1); // Serve to the left player (ball moves left)
    }
  }

  private ball!: Phaser.Physics.Arcade.Sprite;
  private leftPaddle!: Phaser.Physics.Arcade.Sprite;
  private rightPaddle!: Phaser.Physics.Arcade.Sprite;
  private leftScoreText!: Phaser.GameObjects.Text;
  private rightScoreText!: Phaser.GameObjects.Text;
  private leftScore: number = 0;
  private rightScore: number = 0;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private wsKeys!: { W: Phaser.Input.Keyboard.Key, S: Phaser.Input.Keyboard.Key };

  constructor() {
    super('PongScene');
  }

  

  

  

  /**
   * Resets the ball to the center and serves it in a random direction.
   * @param direction - Optional. 1 for serving right, -1 for serving left. Random if not provided.
   */
  private serveBall(direction: number = (Math.random() > 0.5 ? 1 : -1)) {
    this.ball.setPosition(GAME_WIDTH / 2, GAME_HEIGHT / 2);
    this.ball.setVelocity(0); // Stop ball before serving

    // Give a random vertical angle, but not too steep to avoid getting stuck
    const angle = Phaser.Math.Between(-45, 45); // Angle in degrees
    const radians = Phaser.Math.DegToRad(angle);

    // Set initial velocity based on direction and angle
    this.ball.setVelocityX(direction * BALL_INITIAL_SPEED * Math.cos(radians));
    this.ball.setVelocityY(BALL_INITIAL_SPEED * Math.sin(radians));
  }

  /**
   * Callback function when the ball hits a paddle.
   * Adjusts the ball's vertical velocity based on where it hit the paddle.
   */
  private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite) {
    // Calculate the difference between the ball's center and the paddle's center
    const diff = ball.y - paddle.y;
    // Normalize the difference to a range of -1 to 1 (top to bottom of paddle)
    const normalizedDiff = diff / (PADDLE_HEIGHT / 2);

    // Adjust ball's vertical velocity. Hitting near edges makes it go more vertically.
    ball.setVelocityY(ball.body.velocity.y + normalizedDiff * 150); // Add some vertical speed based on hit point

    // Ensure ball maintains a minimum horizontal speed after hit to prevent it from getting stuck
    const minHorizontalSpeed = 150;
    if (Math.abs(ball.body.velocity.x) < minHorizontalSpeed) {
        ball.setVelocityX(Math.sign(ball.body.velocity.x) * minHorizontalSpeed);
    }
  }
}