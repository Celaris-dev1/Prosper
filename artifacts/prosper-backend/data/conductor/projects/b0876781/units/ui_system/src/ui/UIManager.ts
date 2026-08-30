import Phaser from 'phaser';
import { EVENTS } from '../events';

export class UIManager extends Phaser.Scene {  preload() {
    // Load a 1x1 pixel texture for shapes (required for some browsers)
    this.load.image('pixel', 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==');
  }

  create() {
    const { width, height } = this.scale;

    // Create paddles
    this.leftPaddle = this.add.rectangle(30, height / 2, 10, 80, 0xffffff);
    this.rightPaddle = this.add.rectangle(width - 30, height / 2, 10, 80, 0xffffff);

    // Create ball
    this.ball = this.add.rectangle(width / 2, height / 2, 10, 10, 0xffffff);
    this.ballVelocity = new Phaser.Math.Vector2(this.ballSpeed, 0);
    this.ballVelocity.setAngle(Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4));

    // Score text
    this.scoreText = this.add.text(width / 2, 20, '0 : 0', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();
    this.keyW = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.keyS = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);
    this.keyUp = this.cursors.up;
    this.keyDown = this.cursors.down;

    // Menu overlay
    this.menuOverlay = this.add.container(0, 0);
    const menuBg = this.add.rectangle(width / 2, height / 2, width, height, 0x000000, 0.8);
    const title = this.add.text(width / 2, height / 2 - 100, 'PONG', { fontSize: '64px', color: '#fff' }).setOrigin(0.5);
    this.startButton = this.add.rectangle(width / 2, height / 2 + 50, 200, 50, 0x00ff00).setInteractive();
    const startText = this.add.text(width / 2, height / 2 + 50, 'START', { fontSize: '24px', color: '#000' }).setOrigin(0.5);
    this.menuOverlay.add([menuBg, title, this.startButton, startText]);

    // Game over overlay
    this.gameOverOverlay = this.add.container(0, 0);
    const gameOverBg = this.add.rectangle(width / 2, height / 2, width, height, 0x000000, 0.8);
    const gameOverText = this.add.text(width / 2, height / 2 - 100, 'GAME OVER', { fontSize: '64px', color: '#fff' }).setOrigin(0.5);
    this.restartButton = this.add.rectangle(width / 2, height / 2 + 50, 200, 50, 0x00ff00).setInteractive();
    const restartText = this.add.text(width / 2, height / 2 + 50, 'RESTART', { fontSize: '24px', color: '#000' }).setOrigin(0.5);
    this.gameOverOverlay.add([gameOverBg, gameOverText, this.restartButton, restartText]);
    this.gameOverOverlay.setVisible(false);

    // Button events
    this.startButton.on('pointerdown', () => this.startGame());
    this.restartButton.on('pointerdown', () => this.startGame());

    // Show menu
    this.showMenu();
  }

  update(_time: number, _delta: number) {
    if (this.gameState === 'playing') {
      this.movePaddles(delta);
      this.moveBall(delta);
      this.checkCollisions();
      this.checkScore();
    }
  }

  private leftPaddle!: Phaser.GameObjects.Rectangle;
  private rightPaddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Rectangle;
  private leftScore = 0;
  private rightScore = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private menuOverlay!: Phaser.GameObjects.Container;
  private gameOverOverlay!: Phaser.GameObjects.Container;
  private startButton!: Phaser.GameObjects.Rectangle;
  private restartButton!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private keyW!: Phaser.Input.Keyboard.Key;
  private keyS!: Phaser.Input.Keyboard.Key;
  private keyUp!: Phaser.Input.Keyboard.Key;
  private keyDown!: Phaser.Input.Keyboard.Key;
  private gameState: 'menu' | 'playing' | 'gameover' = 'menu';
  private ballSpeed = 300;
  private ballVelocity!: Phaser.Math.Vector2;
  private paddleSpeed = 300;
  private winScore = 5;

  constructor() {
    super('UIManager');
  }

  

  

  

  private movePaddles(delta: number) {
    const step = this.paddleSpeed * (delta / 1000);
    if (this.keyW.isDown) {
      this.leftPaddle.y = Phaser.Math.Clamp(this.leftPaddle.y - step, 40, this.scale.height - 40);
    }
    if (this.keyS.isDown) {
      this.leftPaddle.y = Phaser.Math.Clamp(this.leftPaddle.y + step, 40, this.scale.height - 40);
    }
    if (this.keyUp.isDown) {
      this.rightPaddle.y = Phaser.Math.Clamp(this.rightPaddle.y - step, 40, this.scale.height - 40);
    }
    if (this.keyDown.isDown) {
      this.rightPaddle.y = Phaser.Math.Clamp(this.rightPaddle.y + step, 40, this.scale.height - 40);
    }
  }

  private moveBall(delta: number) {
    const step = this.ballSpeed * (delta / 1000);
    this.ball.x += this.ballVelocity.x * step;
    this.ball.y += this.ballVelocity.y * step;
  }

  private checkCollisions() {
    const { width, height } = this.scale;
    // Top and bottom walls
    if (this.ball.y <= 5 || this.ball.y >= height - 5) {
      this.ballVelocity.y *= -1;
    }
    // Left paddle
    if (this.ball.x <= this.leftPaddle.x + this.leftPaddle.width / 2 + this.ball.width / 2 &&
        this.ball.x >= this.leftPaddle.x - this.leftPaddle.width / 2 - this.ball.width / 2 &&
        this.ball.y >= this.leftPaddle.y - this.leftPaddle.height / 2 &&
        this.ball.y <= this.leftPaddle.y + this.leftPaddle.height / 2) {
      this.ballVelocity.x = Math.abs(this.ballVelocity.x);
      this.ballVelocity.setAngle(Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4));
    }
    // Right paddle
    if (this.ball.x >= this.rightPaddle.x - this.rightPaddle.width / 2 - this.ball.width / 2 &&
        this.ball.x <= this.rightPaddle.x + this.rightPaddle.width / 2 + this.ball.width / 2 &&
        this.ball.y >= this.rightPaddle.y - this.rightPaddle.height / 2 &&
        this.ball.y <= this.rightPaddle.y + this.rightPaddle.height / 2) {
      this.ballVelocity.x = -Math.abs(this.ballVelocity.x);
      this.ballVelocity.setAngle(Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4));
    }
  }

  private checkScore() {
    const { width } = this.scale;
    if (this.ball.x < 0) {
      this.rightScore++;
      this.updateScore();
      this.resetBall(-1);
    } else if (this.ball.x > width) {
      this.leftScore++;
      this.updateScore();
      this.resetBall(1);
    }
    if (this.leftScore >= this.winScore || this.rightScore >= this.winScore) {
      this.gameOver();
    }
  }

  private resetBall(direction: number) {
    this.ball.setPosition(this.scale.width / 2, this.scale.height / 2);
    this.ballVelocity.set(0, 0);
    this.ballVelocity.setAngle(Phaser.Math.FloatBetween(-Math.PI / 4, Math.PI / 4));
    this.ballVelocity.x = direction * this.ballSpeed;
  }

  private updateScore() {
    this.scoreText.setText(`${this.leftScore} : ${this.rightScore}`);
  }

  private startGame() {
    this.leftScore = 0;
    this.rightScore = 0;
    this.updateScore();
    this.resetBall(1);
    this.gameState = 'playing';
    this.menuOverlay.setVisible(false);
    this.gameOverOverlay.setVisible(false);
  }

  private gameOver() {
    this.gameState = 'gameover';
    this.gameOverOverlay.setVisible(true);
  }

  private showMenu() {
    this.gameState = 'menu';
    this.menuOverlay.setVisible(true);
    this.gameOverOverlay.setVisible(false);
  }
}