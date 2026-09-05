import Phaser from 'phaser';

/**
 * Main gameplay scene with HUD, score, lives and simple obstacle logic.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Player ship – a simple rectangle.
    this.player = this.add.rectangle(400, 550, 40, 20, 0x66ccff);
    this.physics.add.existing(this.player);
    /** @type {Phaser.Physics.Arcade.Body} */
    this.player.body.setCollideWorldBounds(true);

    // Input handling.
    this.cursors = this.input.keyboard.createCursorKeys();

    // HUD text.
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#ffffff' });
    this.livesText = this.add.text(10, 35, 'Lives: 3', { fontSize: '20px', color: '#ffffff' });

    // Group for obstacles.
    this.obstacles = this.physics.add.group();

    // Spawn obstacles periodically.
    this.time.addEvent({
      delay: 1500,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });

    // Collision detection between player and obstacles.
    this.physics.add.overlap(this.player, this.obstacles, this.handleCollision, undefined, this);
  }

  update(_time: number, _delta: number) {
    if (this.isGameOver) return;

    // Player movement.
    const speed = 300;
    const body = /** @type {Phaser.Physics.Arcade.Body} */ (this.player.body);
    body.setVelocityX(0);

    if (this.cursors.left.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      body.setVelocityX(speed);
    }

    // Increment score based on _time survived.
    this.score += _delta * 0.01;
    this.scoreText.setText('Score: ' + Math.floor(this.score));

    // Remove obstacles that have left the screen.
    this.obstacles.getChildren().forEach(ob => {
      if (ob.y > 620) {
        ob.destroy();
      }
    });
  }

  /** @type {Phaser.GameObjects.Rectangle} */
  player;
  /** @type {Phaser.Types.Input.Keyboard.CursorKeys} */
  cursors;
  /** @type {Phaser.GameObjects.Group} */
  obstacles;
  /** @type {number} */
  score = 0;
  /** @type {number} */
  lives = 3;
  /** @type {Phaser.GameObjects.Text} */
  scoreText;
  /** @type {Phaser.GameObjects.Text} */
  livesText;
  /** @type {Phaser.GameObjects.Text} */
  gameOverText;
  /** @type {boolean} */
  isGameOver = false;

  constructor() {
    super('GameScene');
  }

  

  

  /**
   * Spawns a single obstacle that moves downward.
   */
  spawnObstacle() {
    if (this.isGameOver) return;

    const x = Phaser.Math.Between(50, 750);
    const obstacle = this.add.rectangle(x, -20, 50, 20, 0xff4444);
    this.physics.add.existing(obstacle);
    /** @type {Phaser.Physics.Arcade.Body} */
    obstacle.body.setVelocityY(200);
    obstacle.body.setImmovable(true);
    this.obstacles.add(obstacle);
  }

  /**
   * Handles collision between the player and an obstacle.
   * @param {Phaser.GameObjects.GameObject} player
   * @param {Phaser.GameObjects.GameObject} obstacle
   */
  handleCollision(player, obstacle) {
    if (this.isGameOver) return;

    obstacle.destroy();
    this.lives -= 1;
    this.livesText.setText('Lives: ' + this.lives);

    if (this.lives <= 0) {
      this.gameOver();
    }
  }

  /**
   * Triggers the game‑over state.
   */
  gameOver() {
    this.isGameOver = true;
    this.physics.pause();
    this.gameOverText = this.add.text(400, 300, 'GAME OVER', {
      fontSize: '48px',
      color: '#ff0000'
    }).setOrigin(0.5);
  }

  
}