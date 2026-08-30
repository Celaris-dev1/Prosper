import Phaser from 'phaser';
import {
  GAME_WIDTH,
  GAME_HEIGHT,
  BALL_RADIUS,
  BALL_SPEED,
  PADDLE_WIDTH,
  PADDLE_HEIGHT,
  PADDLE_SPEED,
  PADDLE_OFFSET,
  SCORE_FONT_SIZE,
  SCORE_COLOR,
  WALL_TOP,
  WALL_BOTTOM,
  WALL_LEFT,
  WALL_RIGHT,
  WINNING_SCORE,
} from '../systems/game_setup/constants';
import { GameState, PaddleState, BallState, ScoreState } from '../systems/game_setup/types';

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    this.validateAssets();

    // Create ball
    const ballSprite = this.add.circle(GAME_WIDTH / 2, GAME_HEIGHT / 2, BALL_RADIUS, 0xffffff);
    this.physics.add.existing(ballSprite);
    const ballBody = ballSprite.body as Phaser.Physics.Arcade.Body;
    ballBody.setCollideWorldBounds(false);
    ballBody.setBounce(1, 1);
    ballBody.setVelocity(BALL_SPEED, BALL_SPEED * 0.5);

    const ball: BallState = {
      sprite: ballSprite,
      velocityX: BALL_SPEED,
      velocityY: BALL_SPEED * 0.5,
      speed: BALL_SPEED,
    };

    // Create paddles
    const leftPaddleSprite = this.add.rectangle(
      PADDLE_OFFSET,
      GAME_HEIGHT / 2,
      PADDLE_WIDTH,
      PADDLE_HEIGHT,
      0xffffff
    );
    this.physics.add.existing(leftPaddleSprite, true); // static body

    const rightPaddleSprite = this.add.rectangle(
      GAME_WIDTH - PADDLE_OFFSET,
      GAME_HEIGHT / 2,
      PADDLE_WIDTH,
      PADDLE_HEIGHT,
      0xffffff
    );
    this.physics.add.existing(rightPaddleSprite, true);

    // Input keys
    const keyW = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    const keyS = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    const keyUp = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.UP);
    const keyDown = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.DOWN);

    const leftPaddle: PaddleState = {
      sprite: leftPaddleSprite,
      upKey: keyW,
      downKey: keyS,
    };

    const rightPaddle: PaddleState = {
      sprite: rightPaddleSprite,
      upKey: keyUp,
      downKey: keyDown,
    };

    // Score texts
    const leftText = this.add.text(GAME_WIDTH / 4, 20, '0', {
      fontSize: SCORE_FONT_SIZE,
      color: SCORE_COLOR,
    });
    const rightText = this.add.text((3 * GAME_WIDTH) / 4, 20, '0', {
      fontSize: SCORE_FONT_SIZE,
      color: SCORE_COLOR,
    });

    const score: ScoreState = {
      leftScore: 0,
      rightScore: 0,
      leftText,
      rightText,
    };

    this.gameState = {
      ball,
      leftPaddle,
      rightPaddle,
      score,
      gameOver: false,
    };

    // Colliders
    this.physics.add.collider(
      ballSprite,
      leftPaddleSprite,
      this.handlePaddleHit as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback,
      undefined,
      this
    );
    this.physics.add.collider(
      ballSprite,
      rightPaddleSprite,
      this.handlePaddleHit as Phaser.Types.Physics.Arcade.ArcadePhysicsCallback,
      undefined,
      this
    );

    // Log successful setup
    console.log('PongScene created successfully');
  }

  update(_time: number, _delta: number) {
    if (this.gameState.gameOver) {
      return;
    }

    // Move paddles
    this.movePaddle(this.gameState.leftPaddle, delta);
    this.movePaddle(this.gameState.rightPaddle, delta);

    // Ball movement (physics handles velocity, but we manually check walls)
    const ballSprite = this.gameState.ball.sprite;
    const ballBody = ballSprite.body as Phaser.Physics.Arcade.Body;

    // Top/bottom wall bounce
    if (ballSprite.y - BALL_RADIUS <= WALL_TOP) {
      ballSprite.y = WALL_TOP + BALL_RADIUS;
      ballBody.setVelocityY(Math.abs(ballBody.velocity.y));
    } else if (ballSprite.y + BALL_RADIUS >= WALL_BOTTOM) {
      ballSprite.y = WALL_BOTTOM - BALL_RADIUS;
      ballBody.setVelocityY(-Math.abs(ballBody.velocity.y));
    }

    // Scoring
    if (ballSprite.x - BALL_RADIUS <= WALL_LEFT) {
      this.scorePoint('right');
    } else if (ballSprite.x + BALL_RADIUS >= WALL_RIGHT) {
      this.scorePoint('left');
    }
  }

  private gameState!: GameState;

  constructor() {
    super('PongScene');
  }

  

  

  

  shutdown() {
    // Clean up event listeners, tweens, etc.
    this.input.keyboard.removeAllKeys();
    this.physics.world.colliders.destroy();
    console.log('PongScene shutdown complete');
  }

  private movePaddle(paddle: PaddleState, delta: number) {
    const body = paddle.sprite.body as Phaser.Physics.Arcade.StaticBody;
    const moveAmount = PADDLE_SPEED * (delta / 1000);

    if (paddle.upKey.isDown) {
      paddle.sprite.y -= moveAmount;
    } else if (paddle.downKey.isDown) {
      paddle.sprite.y += moveAmount;
    }

    // Clamp paddle within walls
    const halfHeight = PADDLE_HEIGHT / 2;
    paddle.sprite.y = Phaser.Math.Clamp(
      paddle.sprite.y,
      WALL_TOP + halfHeight,
      WALL_BOTTOM - halfHeight
    );

    // Update static body position
    body.updateFromGameObject();
  }

  private handlePaddleHit(
    ball: Phaser.GameObjects.Arc,
    paddle: Phaser.GameObjects.Rectangle
  ) {
    const ballBody = ball.body as Phaser.Physics.Arcade.Body;
    const paddleCenter = paddle.y;
    const hitPos = (ball.y - paddleCenter) / (PADDLE_HEIGHT / 2);
    const angle = hitPos * (Math.PI / 4); // max 45 degrees
    const speed = this.gameState.ball.speed;

    ballBody.setVelocity(
      Math.cos(angle) * speed * (ball.x < paddle.x ? -1 : 1),
      Math.sin(angle) * speed
    );
  }

  private scorePoint(side: 'left' | 'right') {
    const score = this.gameState.score;
    if (side === 'left') {
      score.leftScore++;
      score.leftText.setText(score.leftScore.toString());
    } else {
      score.rightScore++;
      score.rightText.setText(score.rightScore.toString());
    }

    // Check win condition
    if (score.leftScore >= WINNING_SCORE || score.rightScore >= WINNING_SCORE) {
      this.gameState.gameOver = true;
      const winner = score.leftScore > score.rightScore ? 'Left' : 'Right';
      this.add.text(GAME_WIDTH / 2, GAME_HEIGHT / 2, `${winner} wins!`, {
        fontSize: '48px',
        color: '#ffffff',
      }).setOrigin(0.5);
    } else {
      this.resetBall();
    }
  }

  private resetBall() {
    const ball = this.gameState.ball;
    ball.sprite.setPosition(GAME_WIDTH / 2, GAME_HEIGHT / 2);
    const ballBody = ball.sprite.body as Phaser.Physics.Arcade.Body;
    const direction = Math.random() > 0.5 ? 1 : -1;
    ballBody.setVelocity(direction * BALL_SPEED, (Math.random() - 0.5) * BALL_SPEED);
  }

  private validateAssets() {
    // Since no external assets are loaded, we only verify that the scene is properly configured.
    // If future assets are added, check this.textures.exists(key) and this.cache.audio.exists(key).
    const requiredTextures: string[] = [];
    const requiredAudio: string[] = [];

    for (const key of requiredTextures) {
      if (!this.textures.exists(key)) {
        console.error(`Missing texture: ${key}`);
      }
    }
    for (const key of requiredAudio) {
      if (!this.cache.audio.exists(key)) {
        console.error(`Missing audio: ${key}`);
      }
    }
  }
}