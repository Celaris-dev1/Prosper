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
      .setDisplaySize(20, 20)
      .setTint(0xffaa00)
      .setCollideWorldBounds(true)
      .setBounce(1);
    this.ball.body.setCircle(10);
    this.ball.setVelocity(150, -150);

    // Bricks
    this.bricks = this.physics.add.staticGroup();
    const brickRows = 5;
    const brickCols = 10;
    const brickWidth = 60;
    const brickHeight = 20;
    const offsetX = (width - brickCols * brickWidth) / 2 + brickWidth / 2;
    const offsetY = 60;

    for (let row = 0; row < brickRows; row++) {
      for (let col = 0; col < brickCols; col++) {
        const x = offsetX + col * brickWidth;
        const y = offsetY + row * brickHeight;
        const brick = this.add.rectangle(x, y, brickWidth - 4, brickHeight - 4, 0x00ff00);
        this.bricks.add(brick);
      }
    }

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Collisions
    this.physics.add.collider(this.ball, this.paddle, this.handleBallPaddleCollision, undefined, this);
    this.physics.add.collider(this.ball, this.bricks, this.handleBallBrickCollision, undefined, this);

    // UI
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '18px', color: '#fff' });
    this.livesText = this.add.text(width - 100, 10, 'Lives: 3', { fontSize: '18px', color: '#fff' });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Paddle movement
    const speed = 400;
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

    // Ball out of bounds (bottom)
    if (this.ball.y > this.scale.height) {
      this.lives--;
      this.livesText.setText('Lives: ' + this.lives);
      if (this.lives <= 0) {
        this.gameOver = true;
        this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
          fontSize: '48px',
          color: '#ff0000'
        }).setOrigin(0.5);
        this.ball.setActive(false).setVisible(false);
      } else {
        // Reset ball position
        this.ball.setPosition(this.scale.width / 2, this.scale.height - 50);
        this.ball.setVelocity(150, -150);
      }
    }
  }

  private paddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.Physics.Arcade.Image;
  private bricks!: Phaser.Physics.Arcade.StaticGroup;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private lives: number = 3;
  private livesText!: Phaser.GameObjects.Text;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  private handleBallPaddleCollision(ball: Phaser.GameObjects.GameObject, paddle: Phaser.GameObjects.GameObject) {
    const paddleBody = (paddle.body as Phaser.Physics.Arcade.StaticBody);
    const diff = ball.x - paddleBody.x;
    const percent = diff / (paddleBody.width / 2);
    const velocity = 300 * percent;
    (ball.body as Phaser.Physics.Arcade.Body).setVelocityX(velocity);
  }

  private handleBallBrickCollision(ball: Phaser.GameObjects.GameObject, brick: Phaser.GameObjects.GameObject) {
    this.bricks.remove(brick, true, true);
    this.score += 10;
    this.scoreText.setText('Score: ' + this.score);
    if (this.bricks.countActive() === 0) {
      this.scene.restart(); // win – restart for simplicity
    }
  }

  
}