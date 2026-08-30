import { Scene } from 'phaser';

const GAME_WIDTH = 800;
const GAME_HEIGHT = 600;
const PADDLE_WIDTH = 16;
const PADDLE_HEIGHT = 100;
const PADDLE_SPEED = 320;
const BALL_SIZE = 14;
const BALL_SPEED = 320;
const WIN_SCORE = 11;

export class PongScene extends Scene {
  private leftPaddle!: Phaser.GameObjects.Rectangle;
  private rightPaddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Rectangle;
  private ballVelocity!: Phaser.Math.Vector2;
  private leftScore = 0;
  private rightScore = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private keyW!: Phaser.Input.Keyboard.Key;
  private keyS!: Phaser.Input.Keyboard.Key;
  private keyR!: Phaser.Input.Keyboard.Key;
  private gameOver = false;

  constructor() {
    super('PongScene');
  }

  preload() {
    // All visuals are drawn primitives; no external assets to load.
  }

  create() {
    this.leftPaddle = this.add.rectangle(40, GAME_HEIGHT / 2, PADDLE_WIDTH, PADDLE_HEIGHT, 0xffffff);
    this.rightPaddle = this.add.rectangle(GAME_WIDTH - 40, GAME_HEIGHT / 2, PADDLE_WIDTH, PADDLE_HEIGHT, 0xffffff);
    this.ball = this.add.rectangle(GAME_WIDTH / 2, GAME_HEIGHT / 2, BALL_SIZE, BALL_SIZE, 0xffffff);

    this.ballVelocity = new Phaser.Math.Vector2(BALL_SPEED, BALL_SPEED * 0.6);

    this.scoreText = this.add
      .text(GAME_WIDTH / 2, 24, '0 : 0', {
        fontFamily: 'monospace',
        fontSize: '32px',
        color: '#ffffff',
      })
      .setOrigin(0.5);

    this.cursors = this.input.keyboard.createCursorKeys();
    this.keyW = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.keyR = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.R);

    this.leftScore = 0;
    this.rightScore = 0;
    this.gameOver = false;
  }

  update(_time: number, delta: number) {
    if (this.gameOver) {
      if (Phaser.Input.Keyboard.JustDown(this.keyR)) {
        this.restart();
      }
      return;
    }

    const dt = delta / 1000;

    // Left paddle: W / S
    if (this.keyW.isDown) {
      this.leftPaddle.y -= PADDLE_SPEED * dt;
    }
    if (this.keyS.isDown) {
      this.leftPaddle.y += PADDLE_SPEED * dt;
    }

    // Right paddle: Up / Down
    if (this.cursors.up.isDown) {
      this.rightPaddle.y -= PADDLE_SPEED * dt;
    }
    if (this.cursors.down.isDown) {
      this.rightPaddle.y += PADDLE_SPEED * dt;
    }

    // Keep paddles inside the play field
    this.leftPaddle.y = Phaser.Math.Clamp(this.leftPaddle.y, PADDLE_HEIGHT / 2, GAME_HEIGHT - PADDLE_HEIGHT / 2);
    this.rightPaddle.y = Phaser.Math.Clamp(this.rightPaddle.y, PADDLE_HEIGHT / 2, GAME_HEIGHT - PADDLE_HEIGHT / 2);

    // Move the ball
    this.ball.x += this.ballVelocity.x * dt;
    this.ball.y += this.ballVelocity.y * dt;

    // Bounce off top / bottom walls
    if (this.ball.y <= BALL_SIZE / 2) {
      this.ball.y = BALL_SIZE / 2;
      this.ballVelocity.y = Math.abs(this.ballVelocity.y);
    } else if (this.ball.y >= GAME_HEIGHT - BALL_SIZE / 2) {
      this.ball.y = GAME_HEIGHT - BALL_SIZE / 2;
      this.ballVelocity.y = -Math.abs(this.ballVelocity.y);
    }

    // Bounce off left paddle
    if (
      this.ballVelocity.x < 0 &&
      this.ball.x - BALL_SIZE / 2 <= this.leftPaddle.x + PADDLE_WIDTH / 2 &&
      this.ball.x - BALL_SIZE / 2 >= this.leftPaddle.x - PADDLE_WIDTH / 2 - 12 &&
      Math.abs(this.ball.y - this.leftPaddle.y) <= PADDLE_HEIGHT / 2 + BALL_SIZE / 2
    ) {
      this.ball.x = this.leftPaddle.x + PADDLE_WIDTH / 2 + BALL_SIZE / 2;
      this.ballVelocity.x = Math.abs(this.ballVelocity.x);
      this.ballVelocity.y = ((this.ball.y - this.leftPaddle.y) / (PADDLE_HEIGHT / 2)) * BALL_SPEED;
    }

    // Bounce off right paddle
    if (
      this.ballVelocity.x > 0 &&
      this.ball.x + BALL_SIZE / 2 >= this.rightPaddle.x - PADDLE_WIDTH / 2 &&
      this.ball.x + BALL_SIZE / 2 <= this.rightPaddle.x + PADDLE_WIDTH / 2 + 12 &&
      Math.abs(this.ball.y - this.rightPaddle.y) <= PADDLE_HEIGHT / 2 + BALL_SIZE / 2
    ) {
      this.ball.x = this.rightPaddle.x - PADDLE_WIDTH / 2 - BALL_SIZE / 2;
      this.ballVelocity.x = -Math.abs(this.ballVelocity.x);
      this.ballVelocity.y = ((this.ball.y - this.rightPaddle.y) / (PADDLE_HEIGHT / 2)) * BALL_SPEED;
    }

    // Ball passes a paddle -> score for the opponent
    if (this.ball.x < -BALL_SIZE) {
      this.rightScore += 1;
      this.afterPoint();
    } else if (this.ball.x > GAME_WIDTH + BALL_SIZE) {
      this.leftScore += 1;
      this.afterPoint();
    }

    this.scoreText.setText(`${this.leftScore} : ${this.rightScore}`);
  }

  private afterPoint(): void {
    if (this.leftScore >= WIN_SCORE || this.rightScore >= WIN_SCORE) {
      this.gameOver = true;
      const winner = this.leftScore > this.rightScore ? 'Left Player' : 'Right Player';
      this.scoreText.setText(`${winner} Wins!  ${this.leftScore} : ${this.rightScore}\nPress R to restart`);
    } else {
      this.resetBall();
    }
  }

  private resetBall(): void {
    this.ball.setPosition(GAME_WIDTH / 2, GAME_HEIGHT / 2);
    const dir = Math.random() < 0.5 ? -1 : 1;
    this.ballVelocity.set(dir * BALL_SPEED, (Math.random() - 0.5) * BALL_SPEED * 0.8);
  }

  private restart(): void {
    this.leftScore = 0;
    this.rightScore = 0;
    this.gameOver = false;
    this.scoreText.setText('0 : 0');
    this.leftPaddle.setPosition(40, GAME_HEIGHT / 2);
    this.rightPaddle.setPosition(GAME_WIDTH - 40, GAME_HEIGHT / 2);
    this.resetBall();
  }
}