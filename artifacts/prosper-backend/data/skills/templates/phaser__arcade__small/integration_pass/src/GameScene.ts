import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, PADDLE_SPEED, BALL_SPEED, BRICK_ROWS, BRICK_COLS, BRICK_GAP, BRICK_HEIGHT, BRICK_TOP_OFFSET } from './config';
import { Paddle, Ball, Brick, checkCollision } from '../core_gameplay';
import { ScoreDisplay, GameOverScreen } from '../ui_system';

export class GameScene extends Phaser.Scene {  preload() {
    // Load placeholder assets (generated via canvas to avoid external files)
    this.load.image('paddle', this.generateTexture(100, 20, 0x66ccff));
    this.load.image('ball', this.generateTexture(16, 16, 0xffcc66));
    this.load.image('brick', this.generateTexture(40, BRICK_HEIGHT, 0xff6666));
  }

  create() {
    // Instantiate core gameplay objects
    this.paddle = new Paddle(this, GAME_WIDTH / 2, GAME_HEIGHT - 30, 100, 20, 0x66ccff);
    this.ball = new Ball(this, GAME_WIDTH / 2, GAME_HEIGHT - 60, 16, 0xffcc66, BALL_SPEED);

    // Create brick group
    this.bricks = this.physics.add.staticGroup();
    const brickWidth = (GAME_WIDTH - (BRICK_COLS + 1) * BRICK_GAP) / BRICK_COLS;
    for (let row = 0; row < BRICK_ROWS; row++) {
      for (let col = 0; col < BRICK_COLS; col++) {
        const x = BRICK_GAP + col * (brickWidth + BRICK_GAP) + brickWidth / 2;
        const y = BRICK_TOP_OFFSET + row * (BRICK_HEIGHT + BRICK_GAP);
        const brick = new Brick(this, x, y, brickWidth, BRICK_HEIGHT, 0xff6666);
        this.bricks.add(brick);
      }
    }

    // UI
    this.scoreDisplay = new ScoreDisplay(this, 10, 10);
    this.gameOverScreen = new GameOverScreen(this, GAME_WIDTH / 2, GAME_HEIGHT / 2);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Collision detection
    this.physics.add.collider(this.ball, this.paddle, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, this.bricks, this.hitBrick, undefined, this);

    // Reset state
    this.score = 0;
    this.gameOver = false;
    this.scoreDisplay.updateScore(this.score);
    this.gameOverScreen.hide();
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Paddle movement
    if (this.cursors.left.isDown) {
      this.paddle.moveLeft(_delta, PADDLE_SPEED);
    } else if (this.cursors.right.isDown) {
      this.paddle.moveRight(_delta, PADDLE_SPEED);
    }

    // Ball movement (handled by physics, but we need to check bounds)
    this.ball.update(_delta);

    // Check if ball fell below screen
    if (this.ball.y > GAME_HEIGHT + 50) {
      this.endGame(false);
    }

    // Check win condition
    if (this.bricks.countActive() === 0) {
      this.endGame(true);
    }
  }

  private paddle!: Paddle;
  private ball!: Ball;
  private bricks!: Phaser.Physics.Arcade.StaticGroup;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private scoreDisplay!: ScoreDisplay;
  private gameOverScreen!: GameOverScreen;
  private score = 0;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private hitPaddle(ball: Phaser.Types.Physics.Arcade.GameObjectWithBody, paddle: Phaser.Types.Physics.Arcade.GameObjectWithBody) {
    // Adjust ball angle based on hit position
    const ballObj = ball as Ball;
    const paddleObj = paddle as Paddle;
    const hitPos = (ballObj.x - paddleObj.x) / paddleObj.width;
    ballObj.setAngleFromHit(hitPos);
  }

  private hitBrick(ball: Phaser.Types.Physics.Arcade.GameObjectWithBody, brick: Phaser.Types.Physics.Arcade.GameObjectWithBody) {
    const brickObj = brick as Brick;
    brickObj.destroy();
    this.score += 10;
    this.scoreDisplay.updateScore(this.score);
  }

  private endGame(won: boolean) {
    this.gameOver = true;
    this.gameOverScreen.show(won, this.score);
  }

  // Helper to generate a simple texture at runtime
  private generateTexture(width: number, height: number, color: number): string {
    const key = `tex_${width}_${height}_${color}`;
    if (this.textures.exists(key)) return key;
    const graphics = this.make.graphics({ x: 0, y: 0 }, false);
    graphics.fillStyle(color, 1);
    graphics.fillRect(0, 0, width, height);
    graphics.generateTexture(key, width, height);
    graphics.destroy();
    return key;
  }
}