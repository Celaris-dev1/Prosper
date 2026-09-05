import Phaser from 'phaser';

/**
 * Main game scene handling player, obstacles, scoring and lives.
 */
class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player ship – a simple rectangle.
    this.player = this.add.rectangle(100, height / 2, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Input handling.
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score and lives UI.
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '18px', color: '#fff' });
    this.livesText = this.add.text(10, 30, 'Lives: 3', { fontSize: '18px', color: '#fff' });

    // Group for obstacles.
    this.obstacles = this.add.group();

    // Spawn obstacles periodically.
    this.time.addEvent({
      delay: 1500,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true,
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;

    // Simple 4‑direction movement.
    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    } else {
      body.setVelocityY(0);
    }

    // Increment score over _time.
    this.score += _delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));

    // Move obstacles leftward and check collisions.
    this.obstacles.getChildren().forEach((obs) => {
      const rect = obs as Phaser.GameObjects.Rectangle;
      rect.x -= (150 * _delta) / 1000;

      // Remove off‑screen obstacles.
      if (rect.x + rect.width < 0) {
        this.obstacles.remove(rect, true, true);
      }

      // Collision detection.
      if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), rect.getBounds())) {
        this.handlePlayerHit();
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
    const { height } = this.scale;
    const size = Phaser.Math.Between(20, 60);
    const yPos = Phaser.Math.Between(size / 2, height - size / 2);
    const obstacle = this.add.rectangle(this.scale.width + size, yPos, size, size, 0xff4444);
    this.physics.add.existing(obstacle);
    this.obstacles.add(obstacle);
  }

  private handlePlayerHit() {
    this.lives -= 1;
    this.livesText.setText('Lives: ' + this.lives);
    if (this.lives <= 0) {
      this.endGame();
    }
  }

  private endGame() {
    this.gameOver = true;
    this.add.text(this.scale.width / 2, this.scale.height / 2, 'GAME OVER', {
      fontSize: '48px',
      color: '#ff0000',
    }).setOrigin(0.5);
    // Stop spawning new obstacles.
    this.time.removeAllEvents();
  }
}

// Game configuration.
const config: Phaser.Types.Core.GameConfig = {
  type: Phaser.AUTO,
  width: 800,
  height: 600,
  backgroundColor: '#000000',
  parent: 'game-container',
  physics: {
    default: 'arcade',
    arcade: {
      debug: false,
    },
  },
  scene: [GameScene],
  scale: {
    mode: Phaser.Scale.FIT,
    autoCenter: Phaser.Scale.CENTER_BOTH,
  },
};

// Launch the game.
new Phaser.Game(config);