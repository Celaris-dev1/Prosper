import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player rectangle
    this.player = this.add.rectangle(width / 2, height - 50, 40, 40, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Obstacles group
    this.obstacles = this.add.group();

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', {
      font: '20px Arial',
      color: '#ffffff'
    });

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(width / 2, height / 2, 'Game Over\nClick to Restart', {
      font: '32px Arial',
      color: '#ff4444',
      align: 'center'
    }).setOrigin(0.5).setVisible(false);

    // Spawn obstacles every second
    this.spawnTimer = this.time.addEvent({
      delay: 1000,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });

    // Enable Arcade physics world bounds
    this.physics.world.setBounds(0, 0, width, height);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Player movement
    const speed = 300;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }

    // Update score
    this.score += delta / 1000;
    this.scoreText.setText('Score: ' + Math.floor(this.score));

    // Move obstacles down and check collisions
    this.obstacles.getChildren().forEach((obj) => {
      const rect = obj as Phaser.GameObjects.Rectangle;
      rect.y += 200 * (delta / 1000); // fall speed

      // Remove off‑screen obstacles
      if (rect.y - rect.height / 2 > this.scale.height) {
        this.obstacles.remove(rect, true, true);
      }

      // Collision detection
      if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), rect.getBounds())) {
        this.handleGameOver();
      }
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private obstacles!: Phaser.GameObjects.Group;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private gameOver: boolean = false;
  private spawnTimer!: Phaser.Time.TimerEvent;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnObstacle() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(20, this.scale.width - 20);
    const obstacle = this.add.rectangle(x, -20, 30, 30, 0xff4444);
    this.physics.add.existing(obstacle);
    this.obstacles.add(obstacle);
  }

  private handleGameOver() {
    this.gameOver = true;
    this.spawnTimer.remove(false);
    this.gameOverText.setVisible(true);
    this.input.once('pointerdown', () => {
      this.scene.restart();
    });
  }
}