import Phaser from 'phaser';

interface PaddleKeys {
  up: Phaser.Input.Keyboard.Key;
  down: Phaser.Input.Keyboard.Key;
}

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('ball', 'assets/ball.png');
    this.load.image('paddle', 'assets/paddle.png');
  }

  create() {
    // Create ball
    this.ball = this.physics.add.image(400, 300, 'ball');
    this.ball.setCollideWorldBounds(true);
    this.ball.setBounce(1, 1);
    this.ball.setVelocity(200, 150);

    // Create paddles
    this.leftPaddle = this.physics.add.image(50, 300, 'paddle');
    this.leftPaddle.setImmovable(true);
    this.leftPaddle.setCollideWorldBounds(true);

    this.rightPaddle = this.physics.add.image(750, 300, 'paddle');
    this.rightPaddle.setImmovable(true);
    this.rightPaddle.setCollideWorldBounds(true);

    // Score text
    this.scoreText = this.add.text(400, 20, '0 : 0', { fontSize: '32px', color: '#fff' }).setOrigin(0.5);

    // Winner text (hidden initially)
    this.winnerText = this.add.text(400, 300, '', { fontSize: '48px', color: '#ff0' }).setOrigin(0.5);
    this.winnerText.setVisible(false);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.leftKeys = {
      up: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
      down: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S)
    };
    this.rightKeys = {
      up: this.cursors.up,
      down: this.cursors.down
    };

    // Colliders with explicit bounce
    const colliderLeft = this.physics.add.collider(this.ball, this.leftPaddle, this.hitPaddle, undefined, this);
    colliderLeft.bounce = 1;
    const colliderRight = this.physics.add.collider(this.ball, this.rightPaddle, this.hitPaddle, undefined, this);
    colliderRight.bounce = 1;

    // World bounds
    this.physics.world.setBounds(0, 0, 800, 600);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Move left paddle with W/S
    if (this.leftKeys.up.isDown) {
      this.leftPaddle.setVelocityY(-300);
    } else if (this.leftKeys.down.isDown) {
      this.leftPaddle.setVelocityY(300);
    } else {
      this.leftPaddle.setVelocityY(0);
    }

    // Move right paddle with Up/Down
    if (this.rightKeys.up.isDown) {
      this.rightPaddle.setVelocityY(-300);
    } else if (this.rightKeys.down.isDown) {
      this.rightPaddle.setVelocityY(300);
    } else {
      this.rightPaddle.setVelocityY(0);
    }

    // Check scoring
    if (this.ball.x < this.leftPaddle.x - 20) {
      this.rightScore++;
      this.updateScore();
      this.resetBall();
    } else if (this.ball.x > this.rightPaddle.x + 20) {
      this.leftScore++;
      this.updateScore();
      this.resetBall();
    }
  }

  private ball!: Phaser.Physics.Arcade.Image;
  private leftPaddle!: Phaser.Physics.Arcade.Image;
  private rightPaddle!: Phaser.Physics.Arcade.Image;
  private scoreText!: Phaser.GameObjects.Text;
  private winnerText!: Phaser.GameObjects.Text;
  private leftScore = 0;
  private rightScore = 0;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private leftKeys!: PaddleKeys;
  private rightKeys!: PaddleKeys;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private hitPaddle() {
    if (this.gameOver) return;

    // Increase ball speed slightly
    const speed = Math.sqrt(this.ball.body.velocity.x ** 2 + this.ball.body.velocity.y ** 2);
    const newSpeed = Math.min(speed * 1.05, 600);
    this.ball.setVelocity(
      (this.ball.body.velocity.x / speed) * newSpeed,
      (this.ball.body.velocity.y / speed) * newSpeed
    );
  }

  private updateScore() {
    this.scoreText.setText(`${this.leftScore} : ${this.rightScore}`);

    if (this.leftScore >= 5 || this.rightScore >= 5) {
      this.gameOver = true;
      const winner = this.leftScore >= 5 ? 'LEFT PLAYER WINS!' : 'RIGHT PLAYER WINS!';
      this.winnerText.setText(winner);
      this.winnerText.setVisible(true);
      this.ball.setVelocity(0, 0);
    }
  }

  private resetBall() {
    if (this.gameOver) return;

    this.ball.setPosition(400, 300);
    this.ball.setVelocity(200 * (Math.random() > 0.5 ? 1 : -1), 150 * (Math.random() > 0.5 ? 1 : -1));
  }
}