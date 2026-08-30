import Phaser from 'phaser';

/**
 * PongScene is the main game scene for the PongCheck game.
 * It handles all core gameplay logic including player input, ball movement,
 * collision detection, scoring, and win/lose conditions.
 */
export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    this.gameWidth = this.scale.width;
    this.gameHeight = this.scale.height;

    // Set world bounds for physics, so objects can collide with the edges of the game area.
    this.physics.world.setBounds(0, 0, this.gameWidth, this.gameHeight);

    // --- Ball Setup ---
    this.ball = this.add.rectangle(this.gameWidth / 2, this.gameHeight / 2, 16, 16, 0xffffff) as any;
    this.physics.add.existing(this.ball); // Add physics body to the rectangle
    (this.ball.body as Phaser.Physics.Arcade.Body)
      .setCollideWorldBounds(true) // Ball bounces off top and bottom walls
      .setBounce(1, 1)             // Full bounce (elastic collision)
      .setVelocity(300, 300)      // Initial velocity
      .setDrag(0, 0);             // No drag to maintain constant speed

    // --- Paddle Setup ---
    const paddleHeight = 96;
    const paddleWidth = 16;
    const paddleOffset = 50; // Distance from the side walls

    // Left Paddle
    this.paddleLeft = this.add.rectangle(paddleOffset, this.gameHeight / 2, paddleWidth, paddleHeight, 0xffffff) as any;
    this.physics.add.existing(this.paddleLeft);
    (this.paddleLeft.body as Phaser.Physics.Arcade.Body)
      .setImmovable(true)         // Paddle does not move when hit
      .setCollideWorldBounds(true); // Paddle stays within top/bottom bounds

    // Right Paddle
    this.paddleRight = this.add.rectangle(this.gameWidth - paddleOffset, this.gameHeight / 2, paddleWidth, paddleHeight, 0xffffff) as any;
    this.physics.add.existing(this.paddleRight);
    (this.paddleRight.body as Phaser.Physics.Arcade.Body)
      .setImmovable(true)
      .setCollideWorldBounds(true);

    // --- Colliders ---
    // Set up collision detection between the ball and paddles.
    // When a collision occurs, the `hitPaddle` method is called.
    this.physics.add.collider(this.ball, this.paddleLeft, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, this.paddleRight, this.hitPaddle, undefined, this);

    // --- Input Setup ---
    // Keyboard keys for left paddle (W/S)
    this.keyW = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    // Cursor keys for right paddle (Up/Down)
    this.cursors = this.input.keyboard!.createCursorKeys();

    // --- Score Text Setup ---
    const scoreStyle = { fontSize: '32px', fill: '#ffffff' };
    this.scoreTextLeft = this.add.text(this.gameWidth / 4, 16, '0', scoreStyle).setOrigin(0.5);
    this.scoreTextRight = this.add.text(this.gameWidth * 3 / 4, 16, '0', scoreStyle).setOrigin(0.5);

    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return; // Stop game logic if game is over
    }

    const paddleSpeed = 400; // Speed at which paddles move

    // --- Left Paddle Movement (W/S keys) ---
    if (this.keyW.isDown) {
      (this.paddleLeft.body as Phaser.Physics.Arcade.Body).setVelocityY(-paddleSpeed);
    } else if (this.keyS.isDown) {
      (this.paddleLeft.body as Phaser.Physics.Arcade.Body).setVelocityY(paddleSpeed);
    } else {
      (this.paddleLeft.body as Phaser.Physics.Arcade.Body).setVelocityY(0); // Stop if no key is pressed
    }

    // --- Right Paddle Movement (Up/Down arrow keys) ---
    if (this.cursors.up?.isDown) {
      (this.paddleRight.body as Phaser.Physics.Arcade.Body).setVelocityY(-paddleSpeed);
    } else if (this.cursors.down?.isDown) {
      (this.paddleRight.body as Phaser.Physics.Arcade.Body).setVelocityY(paddleSpeed);
    } else {
      (this.paddleRight.body as Phaser.Physics.Arcade.Body).setVelocityY(0); // Stop if no key is pressed
    }

    // --- Scoring Logic ---
    // Check if the ball has gone past the left or right boundaries
    if (this.ball.x < 0) {
      this.scoreRight++; // Right player scores
      this.scoreTextRight.setText(this.scoreRight.toString());
      this.resetBall(); // Reset ball to center
    } else if (this.ball.x > this.gameWidth) {
      this.scoreLeft++; // Left player scores
      this.scoreTextLeft.setText(this.scoreLeft.toString());
      this.resetBall(); // Reset ball to center
    }

    // --- Game Over Condition ---
    const winningScore = 7; // First player to reach 7 points wins
    if (this.scoreLeft >= winningScore) {
      this.endGame('Player Left Wins!');
    } else if (this.scoreRight >= winningScore) {
      this.endGame('Player Right Wins!');
    }
  }

  private ball!: Phaser.Physics.Arcade.Sprite;
  private paddleLeft!: Phaser.Physics.Arcade.Sprite;
  private paddleRight!: Phaser.Physics.Arcade.Sprite;

  private keyW!: Phaser.Input.Keyboard.Key;
  private keyS!: Phaser.Input.Keyboard.Key;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;

  private scoreLeft: number = 0;
  private scoreRight: number = 0;
  private scoreTextLeft!: Phaser.GameObjects.Text;
  private scoreTextRight!: Phaser.GameObjects.Text;

  private gameWidth!: number;
  private gameHeight!: number;

  private gameOver: boolean = false;

  constructor() {
    super('PongScene');
  }

  /**
   * Preload assets required for the scene.
   * In this game, we use Phaser's built-in graphics, so no external assets are loaded.
   */
  

  /**
   * Create game objects and set up initial game state.
   */
  

  /**
   * This method is called once per game frame.
   * It contains the main game loop logic for updating game state.
   * @param time The current time.
   * @param delta The delta time since the last frame.
   */
  

  /**
   * Resets the ball to the center of the screen and gives it a new random initial velocity.
   */
  private resetBall() {
    this.ball.setPosition(this.gameWidth / 2, this.gameHeight / 2);
    // Randomize initial direction
    const initialXVelocity = Phaser.Math.Between(0, 1) === 0 ? 300 : -300;
    const initialYVelocity = Phaser.Math.Between(0, 1) === 0 ? 300 : -300;
    (this.ball.body as Phaser.Physics.Arcade.Body).setVelocity(initialXVelocity, initialYVelocity);
  }

  /**
   * Handles the collision between the ball and a paddle.
   * Adjusts the ball's bounce angle and slightly increases its speed.
   * @param ball The ball sprite.
   * @param paddle The paddle sprite that the ball collided with.
   */
  private hitPaddle(ball: Phaser.Physics.Arcade.Sprite, paddle: Phaser.Physics.Arcade.Sprite) {
    const ballBody = ball.body as Phaser.Physics.Arcade.Body;
    const paddleBody = paddle.body as Phaser.Physics.Arcade.Body;

    // Calculate the hit location relative to the paddle's center (-1 to 1)
    const hitLocation = ball.y - paddle.y;
    const normalizedHit = hitLocation / (paddle.displayHeight / 2); // Value between -1 (top) and 1 (bottom)
    const bounceAngle = normalizedHit * (Math.PI / 4); // Max 45 degrees angle

    // Get current speed and slightly increase it
    const currentSpeed = Math.sqrt(ballBody.velocity.x * ballBody.velocity.x + ballBody.velocity.y * ballBody.velocity.y);
    const newSpeed = Math.min(currentSpeed * 1.05, 700); // Increase speed by 5%, cap at 700

    // Apply new velocity based on bounce angle and direction
    ballBody.setVelocityX(Math.cos(bounceAngle) * newSpeed * (ballBody.velocity.x > 0 ? -1 : 1));
    ballBody.setVelocityY(Math.sin(bounceAngle) * newSpeed);
  }

  /**
   * Ends the game, stops ball movement, and displays the winner.
   * @param winnerText The text to display indicating the winner.
   */
  private endGame(winnerText: string) {
    this.gameOver = true;
    (this.ball.body as Phaser.Physics.Arcade.Body).setVelocity(0, 0); // Stop the ball
    this.add.text(this.gameWidth / 2, this.gameHeight / 2, winnerText, { fontSize: '64px', fill: '#ff0000' }).setOrigin(0.5);
    this.input.keyboard!.enabled = false; // Disable further input
  }
}