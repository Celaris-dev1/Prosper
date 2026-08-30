import Phaser from 'phaser';
import { BallSystem, Ball, Paddle } from '../../systems/ball'; // Import BallSystem from this unit

export class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const gameWidth = this.sys.game.config.width as number;
    const gameHeight = this.sys.game.config.height as number;

    // Create paddles (placeholders for paddle_system)
    const paddleWidth = 16;
    const paddleHeight = 96;
    const paddleXOffset = 50;

    this.leftPaddle = {
      gameObject: this.add.rectangle(paddleXOffset, gameHeight / 2, paddleWidth, paddleHeight, 0x00ff00)
    };
    this.rightPaddle = {
      gameObject: this.add.rectangle(gameWidth - paddleXOffset, gameHeight / 2, paddleWidth, paddleHeight, 0x0000ff)
    };

    // Initialize BallSystem
    this.ballSystem = new BallSystem(this, gameWidth, gameHeight);

    // Score text
    this.leftScoreText = this.add.text(gameWidth / 4, 16, '0', { fontSize: '32px', color: '#ffffff' }).setOrigin(0.5);
    this.rightScoreText = this.add.text(gameWidth * 3 / 4, 16, '0', { fontSize: '32px', color: '#ffffff' }).setOrigin(0.5);
  }

  update(_time: number, _delta: number) {
    // Drive the ball system
    const scoreResult = this.ballSystem.update(delta, this.leftPaddle, this.rightPaddle);

    if (scoreResult.scoreLeft) {
      this.leftScore++;
      this.leftScoreText.setText(this.leftScore.toString());
      console.log('Left player scored!');
    } else if (scoreResult.scoreRight) {
      this.rightScore++;
      this.rightScoreText.setText(this.rightScore.toString());
      console.log('Right player scored!');
    }

    // Paddle movement (placeholder for paddle_system)
    // Example: this.leftPaddle.gameObject.y = this.input.y; // For testing, follow mouse
  }

  private ballSystem: BallSystem;
  private leftPaddle: Paddle;
  private rightPaddle: Paddle;
  private leftScore: number = 0;
  private rightScore: number = 0;
  private leftScoreText: Phaser.GameObjects.Text;
  private rightScoreText: Phaser.GameObjects.Text;

  constructor() {
    super('PongScene');
  }

  

  

  
}