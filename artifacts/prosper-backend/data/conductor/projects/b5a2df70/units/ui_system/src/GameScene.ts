import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player: a blue rectangle with physics
    this.player = this.physics.add.image(width / 2, height - 50, '')
      .setDisplaySize(40, 40)
      .setTint(0x66ccff)
      .setCollideWorldBounds(true);
    // Use a graphics texture for the rectangle
    const gfx = this.add.graphics();
    gfx.fillStyle(0x66ccff, 1);
    gfx.fillRect(0, 0, 40, 40);
    gfx.generateTexture('playerTex', 40, 40);
    gfx.destroy();
    this.player.setTexture('playerTex');

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Obstacles group
    this.obstacles = this.physics.add.group();

    // Collision detection
    this.physics.add.overlap(this.player, this.obstacles, this.handleCollision, undefined, this);

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      font: '20px Arial',
      color: '#ffffff'
    }).setDepth(1);

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(width / 2, height / 2, 'Game Over\nClick to Restart', {
      font: '32px Arial',
      color: '#ff4444',
      align: 'center'
    })
      .setOrigin(0.5)
      .setVisible(false)
      .setDepth(2);

    // Spawn obstacles every second
    this.spawnTimer = this.time.addEvent({
      delay: 1000,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });

    // Increment score over time
    this.time.addEvent({
      delay: 500,
      callback: () => {
        if (!this.gameOver) {
          this.score += 1;
          this.scoreText.setText(`Score: ${this.score}`);
        }
      },
      loop: true
    });

    // Restart on pointer down after game over
    this.input.once('pointerdown', () => {
      if (this.gameOver) {
        this.scene.restart();
      }
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Player movement
    const speed = 300;
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    // Remove off‑screen obstacles
    this.obstacles.getChildren().forEach((obs) => {
      const body = obs.body as Phaser.Physics.Arcade.Body;
      if (body.y > this.scale.height + 50) {
        this.obstacles.killAndHide(obs);
        this.obstacles.remove(obs);
      }
    });
  }

  private player!: Phaser.Types.Physics.Arcade.ImageWithDynamicBody;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private obstacles!: Phaser.Physics.Arcade.Group;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private spawnTimer!: Phaser.Time.TimerEvent;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnObstacle() {
    const { width } = this.scale;
    const x = Phaser.Math.Between(20, width - 20);
    const obstacle = this.obstacles.create(x, -20, '')
      .setDisplaySize(30, 30)
      .setTint(0xff4444);
    // Create texture for obstacle
    const gfx = this.add.graphics();
    gfx.fillStyle(0xff4444, 1);
    gfx.fillRect(0, 0, 30, 30);
    gfx.generateTexture('obstacleTex', 30, 30);
    gfx.destroy();
    obstacle.setTexture('obstacleTex');
    obstacle.setVelocityY(200);
    obstacle.setCollideWorldBounds(false);
  }

  private handleCollision(_player: Phaser.GameObjects.GameObject, _obstacle: Phaser.GameObjects.GameObject) {
    this.gameOver = true;
    this.spawnTimer.remove(false);
    this.player.setTint(0x999999);
    this.gameOverText.setVisible(true);
    // Stop all obstacles
    this.obstacles.setVelocityY(0);
  }
}