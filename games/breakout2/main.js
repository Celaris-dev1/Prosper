// src/main.fixed.ts
import Phaser2 from "phaser";

// src/GameScene.fixed.ts
import Phaser from "phaser";
var GameScene = class extends Phaser.Scene {
  preload() {
    this.load.image("hint_player_paddle", "asset_manifest/assets/downloaded/hint_player_paddle/glasspaddle2.png");
    this.load.image("hint_brick_set", "asset_manifest/assets/downloaded/hint_brick_set/Brick_01.png");
    this.load.image("hint_background", "asset_manifest/assets/downloaded/hint_background/bg5.jpg");
    this.load.image("hint_powerup", "asset_manifest/assets/downloaded/hint_powerup/Power_template_1.png");
  }
  create() {
    const { width, height } = this.scale;
    this.add.image(width / 2, height / 2, "hint_background").setDisplaySize(width, height).setDepth(-1);
    this.paddle = this.physics.add.image(width / 2, height - 30, "hint_player_paddle").setScale(0.5).setImmovable(true).setCollideWorldBounds(true);
    this.ball = this.physics.add.image(width / 2, height - 50, "hint_powerup").setDisplaySize(20, 20).setTint(16755200).setCollideWorldBounds(true).setBounce(1);
    this.ball.body.setCircle(10);
    this.ball.setVelocity(150, -150);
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
        const brick = this.add.image(x, y, "hint_brick_set").setDisplaySize(brickWidth - 4, brickHeight - 4).setTint([0xe74c3c,0xf1c40f,0x2ecc71,0x3498db,0x9b59b6][row]);
        this.physics.add.existing(brick, true);
        brick.body.setSize(brickWidth - 4, brickHeight - 4);
        brick.refresh = () => brick.body.updateFromGameObject();
        this.bricks.add(brick);
      }
    }
    this.cursors = this.input.keyboard.createCursorKeys();
    this.physics.add.collider(this.ball, this.paddle, this.handleBallPaddleCollision, void 0, this);
    this.physics.add.collider(this.ball, this.bricks, this.handleBallBrickCollision, void 0, this);
    this.scoreText = this.add.text(10, 10, "Score: 0", { fontSize: "18px", color: "#fff" });
    this.livesText = this.add.text(width - 100, 10, "Lives: 3", { fontSize: "18px", color: "#fff" });
  }
  update(_time, _delta) {
    if (this.gameOver) {
      return;
    }
    const speed = 400;
    if (this.cursors.left?.isDown) {
      this.paddle.body.velocity.x = -speed;
    } else if (this.cursors.right?.isDown) {
      this.paddle.body.velocity.x = speed;
    } else {
      this.paddle.body.velocity.x = 0;
    }
    const halfPaddle = this.paddle.width / 2;
    if (this.paddle.x < halfPaddle) {
      this.paddle.x = halfPaddle;
    } else if (this.paddle.x > this.scale.width - halfPaddle) {
      this.paddle.x = this.scale.width - halfPaddle;
    }
    if (this.ball.y > this.scale.height) {
      this.lives--;
      this.livesText.setText("Lives: " + this.lives);
      if (this.lives <= 0) {
        this.gameOver = true;
        this.add.text(this.scale.width / 2, this.scale.height / 2, "Game Over", {
          fontSize: "48px",
          color: "#ff0000"
        }).setOrigin(0.5);
        this.ball.setActive(false).setVisible(false);
      } else {
        this.ball.setPosition(this.scale.width / 2, this.scale.height - 50);
        this.ball.setVelocity(150, -150);
      }
    }
  }
  paddle;
  ball;
  bricks;
  cursors;
  score = 0;
  scoreText;
  lives = 3;
  livesText;
  gameOver = false;
  constructor() {
    super("GameScene");
  }
  handleBallPaddleCollision(ball, paddle) {
    const paddleBody = paddle.body;
    const diff = ball.x - paddleBody.x;
    const percent = diff / (paddleBody.width / 2);
    const velocity = 300 * percent;
    ball.body.setVelocityX(velocity);
  }
  handleBallBrickCollision(ball, brick) {
    this.bricks.remove(brick, true, true);
    this.score += 10;
    this.scoreText.setText("Score: " + this.score);
    if (this.bricks.countActive() === 0) {
      this.scene.restart();
    }
  }
};

// src/main.fixed.ts
var config = {
  type: Phaser2.AUTO,
  width: 800,
  height: 600,
  backgroundColor: "#000022",
  physics: {
    default: "arcade",
    arcade: {
      gravity: { y: 0 },
      debug: false
    }
  },
  scale: {
    mode: Phaser2.Scale.FIT,
    autoCenter: Phaser2.Scale.CENTER_BOTH
  },
  scene: [GameScene]
};
new Phaser2.Game(config);
