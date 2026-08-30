import Phaser from 'phaser';

class GameScene extends Phaser.Scene {
  constructor() {
    super('GameScene');
  }

  preload() {
    // Load game assets here
  }

  create() {
    // Initialize game objects and setup here
    this.snake = [];
    this.food = null;

    // Example keyboard controls setup
    this.cursors = this.input.keyboard.createCursorKeys();

    // Initialize snake with starting segment
    this.addSnakeSegment(400, 300);
  }

  update(time, delta) {
    // Game logic updates here
    if (this.cursors.left.isDown) {
      // Move logic for left
    } else if (this.cursors.right.isDown) {
      // Move logic for right
    } else if (this.cursors.up.isDown) {
      // Move logic for up
    } else if (this.cursors.down.isDown) {
      // Move logic for down
    }

    // Collision detection with walls and self
    this.checkCollisions();
  }

  addSnakeSegment(x, y) {
    const segment = this.add.rectangle(x, y, 20, 20, 0x00FF00);
    this.snake.push(segment);
  }

  checkCollisions() {
    // Wall collision
    if (this.snake[0].x < 0 || this.snake[0].x > 780 || this.snake[0].y < 0 || this.snake[0].y > 580) {
      this.gameOver();
    }

    // Self collision (simplified, adjust for full implementation)
    for (let i = 1; i < this.snake.length; i++) {
      if (this.snake[0].x === this.snake[i].x && this.snake[0].y === this.snake[i].y) {
        this.gameOver();
      }
    }
  }

  gameOver() {
    this.scene.pause();
    alert("Game Over!");
    // Restart or reset game logic
  }
}

export default GameScene;