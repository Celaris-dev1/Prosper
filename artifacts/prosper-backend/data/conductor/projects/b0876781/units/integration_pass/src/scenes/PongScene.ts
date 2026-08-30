import Phaser from 'phaser';
import UIManager from '../ui/UIManager';

export default class PongScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private ball!: Phaser.Physics.Arcade.Image;
  private leftPaddle!: Phaser.Physics.Arcade.Image;
  private rightPaddle!: Phaser.Physics.Arcade.Image;
  private uiManager!: UIManager;
  private leftScore = 0;
  private rightScore = 0;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private wKey!: Phaser.Input.Keyboard.Key;
  private sKey!: Phaser.Input.Keyboard.Key;

  constructor() {
    super('PongScene');
  }

  preload(): void {
    // No external assets needed; textures are generated in create().
  }

  create(): void {
    this.createTextures();

    // Ball
    this.ball = this.physics.add.image(400, 300, 'ball');
    this.ball.setCollideWorldBounds(true);
    this.ball.setBounce(1, 1);
    this.ball.setVelocity(200, 150);

    // Left paddle
    this.leftPaddle = this.physics.add.image(50, 300, 'paddle');
    this.leftPaddle.setImmovable(true);
    this.leftPaddle.setCollideWorldBounds(true);

    // Right paddle
    this.rightPaddle = this.physics.add.image(750, 300, 'paddle');
    this.rightPaddle.setImmovable(true);
    this.rightPaddle.setCollideWorldBounds(true);

    // Collisions
    this.physics.add.collider(this.ball, this.leftPaddle);
    this.physics.add.collider(this.ball, this.rightPaddle);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();
    this.wKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W);
    this.sKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S);

    // UI
    this.uiManager = new UIManager(this);
    this.uiManager.createScoreText();
  }

  update(): void {
    // Left paddle movement (W/S)
    if (this.wKey.isDown) {
      this.leftPaddle.setVelocityY(-300);
    } else if (this.sKey.isDown) {
      this.leftPaddle.setVelocityY(300);
    } else {
      this.leftPaddle.setVelocityY(0);
    }

    // Right paddle movement (Up/Down)
    if (this.cursors.up.isDown) {
      this.rightPaddle.setVelocityY(-300);
    } else if (this.cursors.down.isDown) {
      this.rightPaddle.setVelocityY(300);
    } else {
      this.rightPaddle.setVelocityY(0);
    }

    // Scoring
    if (this.ball.x < 0) {
      this.rightScore++;
      this.uiManager.updateScore(this.leftScore, this.rightScore);
      this.resetBall();
    } else if (this.ball.x > 800) {
      this.leftScore++;
      this.uiManager.updateScore(this.leftScore, this.rightScore);
      this.resetBall();
    }
  }

  private createTextures(): void {
    if (!this.textures.exists('ball')) {
      const graphics = this.make.graphics({ x: 0, y: 0 });
      graphics.fillStyle(0xffffff);
      graphics.fillCircle(10, 10, 10);
      graphics.generateTexture('ball', 20, 20);
      graphics.destroy();
    }

    if (!this.textures.exists('paddle')) {
      const graphics = this.make.graphics({ x: 0, y: 0 });
      graphics.fillStyle(0xffffff);
      graphics.fillRect(0, 0, 20, 100);
      graphics.generateTexture('paddle', 20, 100);
      graphics.destroy();
    }
  }

  private resetBall(): void {
    this.ball.setPosition(400, 300);
    this.ball.setVelocity(200 * (Math.random() > 0.5 ? 1 : -1), 150 * (Math.random() > 0.5 ? 1 : -1));
  }
}