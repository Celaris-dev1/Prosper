import * as Phaser from 'phaser';
import { submitScore } from '../api.js';

export default class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    // No external assets; create graphics in create()
    // This method is required for the scene to run.
    this.load.on('complete', () => {
      this.createGameObjects();
    });
  }

  create() {
    // Set up game state
    this.state = 'menu';
    this.score = 0;
    this.paddleSpeed = 300;
    this.ballSpeed = 200;

    // Create game objects (called after preload completes)
    this.createGameObjects();

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.spaceKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Score text
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      fontFamily: 'Arial',
      fontSize: '24px',
      color: '#ffffff'
    });

    // Menu text
    this.menuText = this.add.text(400, 300, 'Press SPACE to Start', {
      fontFamily: 'Arial',
      fontSize: '32px',
      color: '#ffffff'
    }).setOrigin(0.5);

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(400, 250, 'Game Over', {
      fontFamily: 'Arial',
      fontSize: '48px',
      color: '#ff0000'
    }).setOrigin(0.5).setVisible(false);

    this.restartText = this.add.text(400, 350, 'Press SPACE to Restart', {
      fontFamily: 'Arial',
      fontSize: '24px',
      color: '#ffffff'
    }).setOrigin(0.5).setVisible(false);

    // Start in menu state
    this.setMenuState();
  }

  createGameObjects() {
    // Paddle
    this.paddle = this.add.rectangle(400, 570, 100, 20, 0x00ff00);
    this.physics.add.existing(this.paddle);
    this.paddle.body.setCollideWorldBounds(true);
    this.paddle.body.immovable = true;

    // Ball
    this.ball = this.add.circle(400, 300, 10, 0xff0000);
    this.physics.add.existing(this.ball);
    this.ball.body.setCollideWorldBounds(true);
    this.ball.body.setBounce(1, 1);

    // Collider between ball and paddle
    this.physics.add.collider(this.ball, this.paddle, this.ballHitPaddle, null, this);
  }

  update(time, delta) {
    if (this.state === 'playing') {
      // Move paddle
      if (this.cursors.left.isDown) {
        this.paddle.x -= this.paddleSpeed * (delta / 1000);
      } else if (this.cursors.right.isDown) {
        this.paddle.x += this.paddleSpeed * (delta / 1000);
      }
      this.paddle.x = Phaser.Math.Clamp(this.paddle.x, 50, 750);

      // Check if ball fell below screen
      if (this.ball.y > 620) {
        this.gameOver();
      }
    } else if (this.state === 'menu' || this.state === 'gameover') {
      if (Phaser.Input.Keyboard.JustDown(this.spaceKey)) {
        this.startGame();
      }
    }
  }

  ballHitPaddle(ball, paddle) {
    this.score++;
    this.scoreText.setText('Score: ' + this.score);
    // Slight speed increase for challenge
    ball.body.velocity.x *= 1.02;
    ball.body.velocity.y *= 1.02;
  }

  startGame() {
    this.state = 'playing';
    this.score = 0;
    this.scoreText.setText('Score: 0');
    this.menuText.setVisible(false);
    this.gameOverText.setVisible(false);
    this.restartText.setVisible(false);

    // Reset ball position and velocity
    this.ball.setPosition(400, 300);
    const angle = Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4);
    const speed = this.ballSpeed;
    this.ball.body.setVelocity(
      Math.cos(angle) * speed,
      Math.sin(angle) * speed
    );
  }

  gameOver() {
    this.state = 'gameover';
    this.ball.body.setVelocity(0, 0);
    this.gameOverText.setVisible(true);
    this.restartText.setVisible(true);
    // Submit score (fire and forget)
    submitScore(this.score).catch(() => {});
  }

  setMenuState() {
    this.state = 'menu';
    this.menuText.setVisible(true);
    this.gameOverText.setVisible(false);
    this.restartText.setVisible(false);
    this.ball.body.setVelocity(0, 0);
    this.ball.setPosition(400, 300);
  }
}