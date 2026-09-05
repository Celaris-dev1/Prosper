import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Player rectangle
    this.player = this.add.rectangle(400, 550, 40, 40, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Group for falling blocks
    this.blocks = this.physics.add.group();

    // Collision detection
    this.physics.add.overlap(this.player, this.blocks, this.handleCollision, undefined, this);

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#ffffff' });

    // Game over text (hidden initially)
    this.gameOverText = this.add.text(400, 300, 'Game Over\nClick to Restart', {
      fontSize: '32px',
      color: '#ff4444',
      align: 'center'
    }).setOrigin(0.5).setVisible(false);

    // Restart on pointer down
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
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }

    // Spawn blocks every 800ms
    this.spawnTimer += delta;
    if (this.spawnTimer > 800) {
      this.spawnTimer = 0;
      const x = Phaser.Math.Between(20, 780);
      const block = this.add.rectangle(x, -20, 30, 30, 0xff4444);
      this.physics.add.existing(block);
      (block.body as Phaser.Physics.Arcade.Body).setVelocityY(200);
      (block.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(false);
      this.blocks.add(block);
    }

    // Remove off‑screen blocks
    this.blocks.getChildren().forEach((b) => {
      const rect = b as Phaser.GameObjects.Rectangle;
      if (rect.y > 620) {
        this.blocks.remove(rect, true, true);
      }
    });

    // Increment score over time
    this.score += delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private blocks!: Phaser.Physics.Arcade.Group;
  private scoreText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private score: number = 0;
  private spawnTimer: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private handleCollision(player: Phaser.GameObjects.GameObject, block: Phaser.GameObjects.GameObject) {
    this.gameOver = true;
    this.gameOverText.setVisible(true);
    // Stop all block movement
    this.blocks.setVelocityY(0);
    // Disable player input
    const body = (player.body as Phaser.Physics.Arcade.Body);
    body.setVelocity(0, 0);
  }
}