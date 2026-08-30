import Phaser from './shim/phaser-shim.js';

// Game Configuration
const config = {
  type: Phaser.CANVAS,
  width: 800,
  height: 600,
  scale: {
    mode: Phaser.Scale.FIT
  },
  scene: [GameScene]
};

// Initialize Phaser Game
const game = new Phaser.Game(config);

// Game Scene Class
class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    // Load assets here
    this.load.image('ship', 'assets/ship.png');
    this.load.image('enemy', 'assets/enemy.png');
    this.load.image('powerUp', 'assets/powerUp.png');
  }

  create() {
    // Initialize player ship
    this.playerShip = this.physics.add.sprite(400, 500, 'ship');
    this.playerShip.setCollideWorldBounds(true);

    // Input Handling
    this.cursors = this.input.keyboard.createCursorKeys();

    // Camera Follow
    this.camera.startFollow(this.playerShip);

    // Enemy Spawner (Basic Implementation)
    this.enemySpawner();

    // Score Text
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '24px' });
    this.score = 0;
  }

  update(time, delta) {
    // Player Movement
    if (this.cursors.left.isDown) {
      this.playerShip.x -= 5;
    } else if (this.cursors.right.isDown) {
      this.playerShip.x += 5;
    }

    // Boundary Check
    if (this.playerShip.x < 0) {
      this.playerShip.x = 0;
    } else if (this.playerShip.x > config.width - this.playerShip.width) {
      this.playerShip.x = config.width - this.playerShip.width;
    }
  }

  enemySpawner() {
    // Basic enemy spawning for demo
    this.time.delayedCall(1000, () => {
      const enemy = this.physics.add.sprite(Phaser.Math.Rand.IntInRange(0, config.width), 0, 'enemy');
      enemy.setVelocityY(100);
      this.enemySpawner(); // Recursive spawn for continuous enemies
    });
  }

  // Collision Detection (Placeholder)
  checkCollisions() {
    // Implement collision logic between player, enemies, and power-ups here
  }
}