import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_player_paddle', 'asset_manifest/assets/downloaded/hint_player_paddle/glasspaddle2.png');
    this.load.image('hint_brick_set', 'asset_manifest/assets/downloaded/hint_brick_set/Brick_01.png');
    this.load.image('hint_background', 'asset_manifest/assets/downloaded/hint_background/bg5.jpg');
    this.load.image('hint_powerup', 'asset_manifest/assets/downloaded/hint_powerup/Power_template_1.png');
  }

  create() {
    const { width, height } = this.scale;

    // Paddle
    this.paddle = this.add.rectangle(width / 2, height - 30, 100, 20, 0x66ccff);
    this.physics.add.existing(this.paddle, true); // static body

    // Ball
    this.ball = this.physics.add.image(width / 2, height - 50, '')
      .setCircle(10)
      .setBounce(1, 1)
      .setCollideWorldBounds(true);
    this.ball.setDisplaySize(20, 20);
    this.ball.setTint(0xffaa00);
    this.ball.setVelocity(150, -150);

    // Bricks
    this.bricks = this.physics.add.staticGroup();
    const brickRows = 5;
    const brickCols = 10;
    const brickWidth = 60;
    const brickHeight = 20;
    const offsetX = (width - brickCols * brickWidth) / 2 + brickWidth / 2;
    const offsetY = 80;

    for (let row = 0; row < brickRows; row++) {
      for (let col = 0; col < brickCols; col++) {
        const x = offsetX + col * brickWidth;
        const y = offsetY + row * brickHeight;
        const brick = this.add.rectangle(x, y, brickWidth - 4, brickHeight - 4, 0x00ff00);
        this.physics.add.existing(brick, true);
        this.bricks.add(brick);
      }
    }

    // Collisions
    this.physics.add.collider(this.ball, this.paddle);
    this.physics.add.collider(this.ball, this.bricks, this.handleBrickCollision, undefined, this);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score UI
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      font: '20px Arial',
      color: '#ffffff'
    }).setDepth(1);

    // Game Over UI (hidden initially)
    this.gameOverText = this.add.text(width / 2, height / 2, 'GAME OVER', {
      font: '48px Arial',
      color: '#ff0000'
    }).setOrigin(0.5).setVisible(false);
  }

  update(_time: number, _delta: number) {
    if (this.isGameOver) {
      return;
    }

    // Paddle movement
    const speed = 300;
    if (this.cursors.left?.isDown) {
      this.paddle.body.velocity.x = -speed;
    } else if (this.cursors.right?.isDown) {
      this.paddle.body.velocity.x = speed;
    } else {
      this.paddle.body.velocity.x = 0;
    }

    // Keep paddle within bounds
    const halfPaddle = this.paddle.width / 2;
    if (this.paddle.x < halfPaddle) {
      this.paddle.x = halfPaddle;
    } else if (this.paddle.x > this.scale.width - halfPaddle) {
      this.paddle.x = this.scale.width - halfPaddle;
    }

    // Check ball out of bounds (bottom)
    if (this.ball.y > this.scale.height) {
      this.endGame(false);
    }
  }

  private paddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.Physics.Arcade.Image;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private bricks!: Phaser.Physics.Arcade.StaticGroup;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private isGameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  private handleBrickCollision(ball: Phaser.GameObjects.GameObject, brick: Phaser.GameObjects.GameObject) {
    // Remove brick
    this.bricks.remove(brick, true, true);
    // Update score
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);

    // Check win condition
    if (this.bricks.countActive() === 0) {
      this.endGame(true);
    }
  }

  private endGame(victory: boolean) {
    this.isGameOver = true;
    this.ball.setVelocity(0, 0);
    this.gameOverText.setText(victory ? 'YOU WIN!' : 'GAME OVER');
    this.gameOverText.setVisible(true);
  }

  
}