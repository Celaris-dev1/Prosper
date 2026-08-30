import Phaser from 'phaser';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Set world bounds for the physics engine
    this.physics.world.setBounds(0, 0, this.GAME_WIDTH, this.GAME_HEIGHT);

    // Create paddles
    this.leftPaddle = this.physics.add.sprite(50, this.GAME_HEIGHT / 2, 'paddle')
      .setDisplaySize(20, 100)
      .setImmovable(true)
      .setCollideWorldBounds(true)
      .setTint(0x00ff00); // Green paddle
    this.rightPaddle = this.physics.add.sprite(this.GAME_WIDTH - 50, this.GAME_HEIGHT / 2, 'paddle')
      .setDisplaySize(20, 100)
      .setImmovable(true)
      .setCollideWorldBounds(true)
      .setTint(0xff0000); // Red paddle

    // Create ball
    this.ball = this.physics.add.sprite(this.GAME_WIDTH / 2, this.GAME_HEIGHT / 2, 'ball')
      .setDisplaySize(20, 20)
      .setBounce(1)
      .setCollideWorldBounds(true) // Collide with top and bottom walls
      .setTint(0xffffff); // White ball

    // Set ball to not collide with left/right world bounds, but detect when it passes
    this.ball.body!.onWorldBounds = true;
    this.physics.world.on('worldbounds', this.handleBallWorldBounds, this);

    // Add colliders between ball and paddles
    this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);

    // Initialize scores
    this.leftScore = 0;
    this.rightScore = 0;

    // Create score text
    const scoreTextStyle = { fontSize: '32px', fill: '#fff' };
    this.leftScoreText = this.add.text(this.GAME_WIDTH / 4, 50, '0', scoreTextStyle).setOrigin(0.5);
    this.rightScoreText = this.add.text(this.GAME_WIDTH * 3 / 4, 50, '0', scoreTextStyle).setOrigin(0.5);

    // Input setup
    this.keyW = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Serve the ball to start the game
    this.serveBall();
  }

  update(_time: number, _delta: number) {
    // Left paddle movement
    if (this.keyW.isDown) {
      this.leftPaddle.setVelocityY(-this.PADDLE_SPEED);
    } else if (this.keyS.isDown) {
      this.leftPaddle.setVelocityY(this.PADDLE_SPEED);
    } else {
      this.leftPaddle.setVelocityY(0);
    }

    // Right paddle movement
    if (this.cursors.up.isDown) {
      this.rightPaddle.setVelocityY(-this.PADDLE_SPEED);
    } else if (this.cursors.down.isDown) {
      this.rightPaddle.setVelocityY(this.PADDLE_SPEED);
    } else {
      this.rightPaddle.setVelocityY(0);
    }
  }

  private ball!: Phaser.Physics.Arcade.Sprite;
  private leftPaddle!: Phaser.Physics.Arcade.Sprite;
  private rightPaddle!: Phaser.Physics.Arcade.Sprite;
  private leftScoreText!: Phaser.GameObjects.Text;
  private rightScoreText!: Phaser.GameObjects.Text;
  private leftScore: number = 0;
  private rightScore: number = 0;

  private keyW!: Phaser.Input.Keyboard.Key;
  private keyS!: Phaser.Input.Keyboard.Key;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;

  private readonly PADDLE_SPEED: number = 300;
  private readonly BALL_INITIAL_SPEED: number = 300;
  private readonly GAME_WIDTH: number = 800;
  private readonly GAME_HEIGHT: number = 600;

  constructor() {
    super('PongScene');
  }

  

  

  

  private serveBall(): void {
    this.ball.setPosition(this.GAME_WIDTH / 2, this.GAME_HEIGHT / 2);
    this.ball.setVelocity(0); // Stop the ball temporarily

    // Randomize initial direction
    const xDirection = Phaser.Math.RND.pick([-1, 1]);
    const yDirection = Phaser.Math.RND.pick([-1, 1]);

    // Add a slight delay before launching the ball
    this.time.delayedCall(500, () => {
      this.ball.setVelocity(xDirection * this.BALL_INITIAL_SPEED, yDirection * this.BALL_INITIAL_SPEED);
    }, [], this);
  }

  private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite): void {
    // Calculate where the ball hit the paddle relative to its center
    const hitLocation = ball.y - paddle.y;
    const normalizedHit = hitLocation / (paddle.displayHeight / 2); // -1 to 1

    // Adjust ball's vertical velocity based on hit location
    // More extreme angles for hits closer to the paddle's ends
    const newYVelocity = normalizedHit * this.BALL_INITIAL_SPEED * 0.7; // 0.7 is a factor to control max angle
    ball.setVelocityY(newYVelocity);

    // Ensure ball's horizontal speed is maintained and reversed
    // If ball is moving left and hits left paddle, it should go right
    // If ball is moving right and hits right paddle, it should go left
    const currentXVelocity = ball.body!.velocity.x;
    const newXVelocity = Math.abs(currentXVelocity) * (paddle === this.leftPaddle ? 1 : -1);
    ball.setVelocityX(newXVelocity);
  }

  private handleBallWorldBounds(body: Phaser.Physics.Arcade.Body, up: boolean, down: boolean, left: boolean, right: boolean): void {
    if (body === this.ball.body) {
      if (left) {
        // Ball passed left paddle, right player scores
        this.rightScore++;
        this.rightScoreText.setText(this.rightScore.toString());
        this.serveBall();
      } else if (right) {
        // Ball passed right paddle, left player scores
        this.leftScore++;
        this.leftScoreText.setText(this.leftScore.toString());
        this.serveBall();
      }
      // Top/bottom bounds are handled by setBounce(1)
    }
  }
}