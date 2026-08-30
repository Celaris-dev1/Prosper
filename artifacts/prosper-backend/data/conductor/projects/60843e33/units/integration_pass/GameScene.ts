import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  private paddle!: Phaser.Physics.Arcade.Image;
  private ball!: Phaser.Physics.Arcade.Image;
  private bricks!: Phaser.Physics.Arcade.StaticGroup;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private winText!: Phaser.GameObjects.Text;
  private score = 0;
  private lives = 3;
  private gameOver = false;
  private ballSpeed = 300;
  private ballDirection = new Phaser.Math.Vector2(1, -1);

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // Create textures programmatically so no external assets are needed.
    const paddleTexture = this.textures.createCanvas('paddle', 120, 20);
    if (paddleTexture) {
      const ctx = paddleTexture.getContext();
      ctx.fillStyle = '#ffffff';
      ctx.fillRect(0, 0, 120, 20);
      paddleTexture.refresh();
    }

    const ballTexture = this.textures.createCanvas('ball', 16, 16);
    if (ballTexture) {
      const ctx = ballTexture.getContext();
      ctx.fillStyle = '#ffffff';
      ctx.beginPath();
      ctx.arc(8, 8, 8, 0, Math.PI * 2);
      ctx.fill();
      ballTexture.refresh();
    }

    const brickTexture = this.textures.createCanvas('brick', 60, 20);
    if (brickTexture) {
      const ctx = brickTexture.getContext();
      ctx.fillStyle = '#ff0000';
      ctx.fillRect(0, 0, 60, 20);
      brickTexture.refresh();
    }
  }

  create(): void {
    this.physics.world.setBoundsCollision(true, true, true, false);

    // Paddle
    this.paddle = this.physics.add.image(400, 560, 'paddle');
    this.paddle.setCollideWorldBounds(true);
    this.paddle.setImmovable(true);

    // Ball
    this.ball = this.physics.add.image(400, 540, 'ball');
    this.ball.setCollideWorldBounds(true);
    this.ball.setBounce(1, 1);
    this.ball.setVelocity(this.ballSpeed * this.ballDirection.x, this.ballSpeed * this.ballDirection.y);

    // Bricks
    this.bricks = this.physics.add.staticGroup();
    const brickWidth = 60;
    const brickHeight = 20;
    const gap = 10;
    const startX = 70;
    const startY = 80;
    const rows = 5;
    const cols = 10;
    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const x = startX + col * (brickWidth + gap);
        const y = startY + row * (brickHeight + gap);
        this.bricks.create(x, y, 'brick');
      }
    }

    // Colliders
    this.physics.add.collider(this.ball, this.paddle, this.hitPaddle, undefined, this);
    this.physics.add.collider(this.ball, this.bricks, this.hitBrick, undefined, this);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.livesText = this.add.text(16, 40, 'Lives: 3', { fontSize: '20px', color: '#fff' });
    this.winText = this.add.text(400, 300, '', { fontSize: '48px', color: '#0f0' }).setOrigin(0.5);
  }

  update(): void {
    if (this.gameOver) {
      return;
    }

    // Paddle movement
    if (this.cursors.left.isDown) {
      this.paddle.setVelocityX(-400);
    } else if (this.cursors.right.isDown) {
      this.paddle.setVelocityX(400);
    } else {
      this.paddle.setVelocityX(0);
    }

    // Ball out of bounds (bottom)
    if (this.ball.y > this.physics.world.bounds.height + 20) {
      this.lives--;
      this.livesText.setText(`Lives: ${this.lives}`);
      if (this.lives <= 0) {
        this.gameOver = true;
        this.winText.setText('GAME OVER').setColor('#f00');
        this.scene.restart();
      } else {
        this.resetBall();
      }
    }

    // Win condition: all bricks destroyed
    if (this.bricks.countActive() === 0) {
      this.gameOver = true;
      this.winText.setText('YOU WIN!').setColor('#0f0');
      this.scene.restart();
    }
  }

  private hitPaddle(): void {
    // Adjust ball angle based on where it hits the paddle
    const diff = this.ball.x - this.paddle.x;
    const maxAngle = 60 * Math.PI / 180;
    const angle = diff / (this.paddle.width / 2) * maxAngle;
    const speed = this.ballSpeed;
    this.ball.setVelocity(Math.sin(angle) * speed, -Math.cos(angle) * speed);
  }

  private hitBrick(_ball: Phaser.Types.Physics.Arcade.GameObjectWithBody, brick: Phaser.Types.Physics.Arcade.GameObjectWithBody): void {
    const brickObj = brick as Phaser.Physics.Arcade.Image;
    brickObj.destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private resetBall(): void {
    this.ball.setPosition(400, 540);
    this.ball.setVelocity(this.ballSpeed * this.ballDirection.x, this.ballSpeed * this.ballDirection.y);
  }
}