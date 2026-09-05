import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_player_paddle', 'asset_manifest/assets/downloaded/hint_player_paddle/glasspaddle2.png');
    this.load.image('hint_brick_set', 'asset_manifest/assets/downloaded/hint_brick_set/Brick_01.png');
    this.load.image('hint_background', 'asset_manifest/assets/downloaded/hint_background/bg5.jpg');
    this.load.image('hint_powerup', 'asset_manifest/assets/downloaded/hint_powerup/Power_template_1.png');
  }

  create() {
    // Create paddle
    this.paddle = this.add.rectangle(400, 560, 120, 20, 0x66ccff);
    this.physics.add.existing(this.paddle, true); // static body

    // Create ball
    this.ball = this.add.circle(400, 540, 10, 0xffaa00);
    this.physics.add.existing(this.ball);
    const ballBody = this.ball.body as Phaser.Physics.Arcade.Body;
    ballBody.setCollideWorldBounds(true);
    ballBody.setBounce(1, 1);
    ballBody.setVelocity(200, -200);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#ffffff' });

    // Bricks
    this.bricks = this.physics.add.staticGroup();
    const brickColors = [0xe74c3c, 0xf1c40f, 0x2ecc71];
    const rows = 3;
    const cols = 10;
    const brickWidth = 60;
    const brickHeight = 20;
    const offsetX = (800 - cols * brickWidth) / 2 + brickWidth / 2;
    const offsetY = 80;

    for (let row = 0; row < rows; row++) {
      for (let col = 0; col < cols; col++) {
        const x = offsetX + col * brickWidth;
        const y = offsetY + row * brickHeight;
        const brick = this.add.rectangle(x, y, brickWidth - 4, brickHeight - 4, brickColors[row]);
        this.physics.add.existing(brick, true);
        this.bricks.add(brick);
      }
    }

    // Collisions
    this.physics.add.collider(this.ball, this.paddle, this.handleBallPaddleCollision, undefined, this);
    this.physics.add.collider(this.ball, this.bricks, this.handleBallBrickCollision, undefined, this);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Paddle movement
    const speed = 400;
    const paddleBody = this.paddle.body as Phaser.Physics.Arcade.StaticBody;
    if (this.cursors.left?.isDown) {
      this.paddle.x = Phaser.Math.Clamp(this.paddle.x - speed * _delta / 1000, 60, 740);
    } else if (this.cursors.right?.isDown) {
      this.paddle.x = Phaser.Math.Clamp(this.paddle.x + speed * _delta / 1000, 60, 740);
    }
    paddleBody.updateFromGameObject();

    // Check for ball falling below paddle (lose condition)
    if (this.ball.y > 600) {
      this.gameOver = true;
      this.add.text(400, 300, 'GAME OVER', { fontSize: '48px', color: '#ff0000' }).setOrigin(0.5);
      (this.ball.body as Phaser.Physics.Arcade.Body).setVelocity(0, 0);
    }
  }

  private paddle!: Phaser.GameObjects.Rectangle;
  private ball!: Phaser.GameObjects.Arc;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private bricks!: Phaser.Physics.Arcade.StaticGroup;
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  private handleBallPaddleCollision(ballObj: Phaser.GameObjects.GameObject, paddleObj: Phaser.GameObjects.GameObject) {
    const ballBody = (ballObj.body as Phaser.Physics.Arcade.Body);
    // Add a slight horizontal variation based on where the ball hits the paddle
    const diff = ballObj.x - paddleObj.x;
    ballBody.setVelocityX(ballBody.velocity.x + diff * 5);
  }

  private handleBallBrickCollision(ballObj: Phaser.GameObjects.GameObject, brickObj: Phaser.GameObjects.GameObject) {
    this.bricks.remove(brickObj, true, true);
    this.score += 10;
    this.scoreText.setText('Score: ' + this.score);
    // Check win condition
    if (this.bricks.countActive() === 0) {
      this.gameOver = true;
      this.add.text(400, 300, 'YOU WIN!', { fontSize: '48px', color: '#00ff00' }).setOrigin(0.5);
      (ballObj.body as Phaser.Physics.Arcade.Body).setVelocity(0, 0);
    }
  }

  
}