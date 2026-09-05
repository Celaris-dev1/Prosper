import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player ship – a small rectangle
    this.player = this.add.rectangle(width / 2, height - 60, 30, 30, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score / Lives UI
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '18px', color: '#fff' });
    this.livesText = this.add.text(10, 30, 'Lives: 3', { fontSize: '18px', color: '#fff' });

    // Obstacles group
    this.obstacles = this.add.group();

    // Spawn obstacles periodically
    this.time.addEvent({
      delay: 1500,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true,
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    const speed = 300;
    const body = this.player.body as Phaser.Physics.Arcade.Body;

    // Horizontal movement
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }

    // Simple scoring: increase over _time
    this.score += _delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));

    // Collision detection
    this.physics.world.overlap(this.player, this.obstacles, this.handleCollision, undefined, this);

    // Remove off‑screen obstacles
    this.obstacles.getChildren().forEach((obj) => {
      const rect = obj as Phaser.GameObjects.Rectangle;
      if (rect.y - rect.height > this.scale.height) {
        rect.destroy();
      }
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private obstacles!: Phaser.GameObjects.Group;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private lives: number = 3;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  private spawnObstacle() {
    const { width } = this.scale;
    const size = Phaser.Math.Between(40, 80);
    const x = Phaser.Math.Between(size / 2, width - size / 2);
    const y = -size; // start above view

    const obstacle = this.add.rectangle(x, y, size, size, 0xff4444);
    this.physics.add.existing(obstacle);
    const body = obstacle.body as Phaser.Physics.Arcade.Body;
    body.setVelocityY(Phaser.Math.Between(100, 200));
    body.setAngularVelocity(Phaser.Math.Between(-200, 200));
    body.setCollideWorldBounds(false);
    this.obstacles.add(obstacle);
  }

  

  private handleCollision(player: Phaser.GameObjects.GameObject, obstacle: Phaser.GameObjects.GameObject) {
    obstacle.destroy();
    this.lives -= 1;
    this.livesText.setText('Lives: ' + this.lives);
    if (this.lives <= 0) {
      this.endGame();
    }
  }

  private endGame() {
    this.gameOver = true;
    this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
      fontSize: '48px',
      color: '#ff0000',
    }).setOrigin(0.5);
    this.physics.pause();
  }
}