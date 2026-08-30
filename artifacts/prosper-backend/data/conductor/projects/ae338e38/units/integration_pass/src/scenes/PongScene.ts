import Phaser from 'phaser';
import {
  GAME_WIDTH,
  GAME_HEIGHT,
  PADDLE_WIDTH,
  PADDLE_HEIGHT,
  PADDLE_SPEED,
  BALL_SIZE,
  BALL_SPEED,
  SCORE_LIMIT,
  WALL_PADDING
} from '../config';
import { PongGame } from '../core_gameplay';
import { UIManager } from '../ui_system';
import { ASSETS } from '../asset_manifest';
import { COLORS } from '../design_subagent';

export class PongScene extends Phaser.Scene {  preload() {
    this.load.image('ball', ASSETS.ball);
    this.load.image('paddle', ASSETS.paddle);
  }

  create() {
    this.cameras.main.setBackgroundColor(COLORS.background);

    this.leftPaddle = this.add.rectangle(
      WALL_PADDING,
      GAME_HEIGHT / 2,
      PADDLE_WIDTH,
      PADDLE_HEIGHT,
      COLORS.paddle
    );
    this.rightPaddle = this.add.rectangle(
      GAME_WIDTH - WALL_PADDING,
      GAME_HEIGHT / 2,
      PADDLE_WIDTH,
      PADDLE_HEIGHT,
      COLORS.paddle
    );

    this.ball = this.add.rectangle(
      GAME_WIDTH / 2,
      GAME_HEIGHT / 2,
      BALL_SIZE,
      BALL_SIZE,
      COLORS.ball
    );

    this.leftScoreText = this.add.text(GAME_WIDTH / 4, 20, '0', {
      fontSize: '32px',
      color: '#ffffff'
    });
    this.rightScoreText = this.add.text((3 * GAME_WIDTH) / 4, 20, '0', {
      fontSize: '32px',
      color: '#ffffff'
    });

    this.cursors = this.input.keyboard!.createCursorKeys();
    this.input.keyboard!.on('keydown-W', () => this.pongGame.setLeftPaddleDirection(-1));
    this.input.keyboard!.on('keydown-S', () => this.pongGame.setLeftPaddleDirection(1));
    this.input.keyboard!.on('keyup-W', () => this.pongGame.setLeftPaddleDirection(0));
    this.input.keyboard!.on('keyup-S', () => this.pongGame.setLeftPaddleDirection(0));
    this.input.keyboard!.on('keydown-UP', () => this.pongGame.setRightPaddleDirection(-1));
    this.input.keyboard!.on('keydown-DOWN', () => this.pongGame.setRightPaddleDirection(1));
    this.input.keyboard!.on('keyup-UP', () => this.pongGame.setRightPaddleDirection(0));
    this.input.keyboard!.on('keyup-DOWN', () => this.pongGame.setRightPaddleDirection(0));

    this.pongGame = new PongGame({
      width: GAME_WIDTH,
      height: GAME_HEIGHT,
      paddleWidth: PADDLE_WIDTH,
      paddleHeight: PADDLE_HEIGHT,
      paddleSpeed: PADDLE_SPEED,
      ballSize: BALL_SIZE,
      ballSpeed: BALL_SPEED,
      scoreLimit: SCORE_LIMIT
    });
    this.uiManager = new UIManager(this);
    this.uiManager.updateScore(0, 0);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    this.pongGame.update(delta);

    const state = this.pongGame.getState();
    this.leftPaddle.y = state.leftPaddleY;
    this.rightPaddle.y = state.rightPaddleY;
    this.ball.x = state.ballX;
    this.ball.y = state.ballY;

    this.uiManager.updateScore(state.leftScore, state.rightScore);

    if (state.leftScore >= SCORE_LIMIT || state.rightScore >= SCORE_LIMIT) {
      this.gameOver = true;
      this.add.text(GAME_WIDTH / 2, GAME_HEIGHT / 2, 'Game Over', {
        fontSize: '48px',
        color: '#ffffff'
      }).setOrigin(0.5);
    }
  }

  private pongGame!: PongGame;
  private uiManager!: UIManager;
  private leftPaddle!: Phaser.GameObjects.Rectangle;
  private rightPaddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private leftScoreText!: Phaser.GameObjects.Text;
  private rightScoreText!: Phaser.GameObjects.Text;
  private gameOver = false;

  constructor() {
    super('PongScene');
  }

  

  

  
}