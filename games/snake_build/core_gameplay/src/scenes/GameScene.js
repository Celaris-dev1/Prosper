import Phaser from 'phaser';
import {
  GRID_SIZE,
  TILE_SIZE,
  BOARD_WIDTH,
  BOARD_HEIGHT,
  MOVE_INTERVAL,
  SCORE_PER_APPLE,
  INITIAL_SNAKE_LENGTH,
  START_DIRECTION,
} from '../config.js';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_snake_head', 'asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png');
    this.load.image('hint_snake_body', 'asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG');
    this.load.image('hint_apple', 'asset_manifest/assets/downloaded/hint_apple/sprite_0.png');
    this.load.image('hint_background_tile', 'asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png');
    this.load.image('hint_grid_overlay', 'asset_manifest/assets/downloaded/hint_grid_overlay/gms_16autotile_template.png');
  }

  create() {
    // Board background
    this.add.rectangle(BOARD_WIDTH / 2, BOARD_HEIGHT / 2, BOARD_WIDTH, BOARD_HEIGHT, 0x0f0f23);

    // Snake state
    this.snake = [];
    this.snakeRects = [];
    this.direction = { ...START_DIRECTION };
    this.nextDirection = { ...START_DIRECTION };
    this.moveTimer = 0;
    this.score = 0;
    this.gameOver = false;

    // Initialize snake in the center, moving right
    const startX = Math.floor(GRID_SIZE / 2);
    const startY = Math.floor(GRID_SIZE / 2);
    for (let i = 0; i < INITIAL_SNAKE_LENGTH; i++) {
      this.snake.push({ x: startX - i, y: startY });
    }

    // Create rectangles for each segment
    this.snake.forEach((seg) => {
      const rect = this.add.rectangle(
        seg.x * TILE_SIZE + TILE_SIZE / 2,
        seg.y * TILE_SIZE + TILE_SIZE / 2,
        TILE_SIZE - 2,
        TILE_SIZE - 2,
        0x66ccff
      );
      this.snakeRects.push(rect);
    });

    // Apple
    this.apple = this.add.rectangle(0, 0, TILE_SIZE - 2, TILE_SIZE - 2, 0xff4444);
    this.spawnApple();

    // Score text
    this.scoreText = this.add.text(10, 10, `Score: ${this.score}`, {
      fontSize: '20px',
      fill: '#ffffff',
      fontFamily: 'Arial',
    });

    // Game over text (hidden initially)
    this.gameOverText = this.add
      .text(BOARD_WIDTH / 2, BOARD_HEIGHT / 2, 'GAME OVER', {
        fontSize: '48px',
        fill: '#ff0000',
        fontFamily: 'Arial',
        fontStyle: 'bold',
      })
      .setOrigin(0.5)
      .setVisible(false);

    this.restartText = this.add
      .text(BOARD_WIDTH / 2, BOARD_HEIGHT / 2 + 60, 'Press R to restart', {
        fontSize: '20px',
        fill: '#ffffff',
        fontFamily: 'Arial',
      })
      .setOrigin(0.5)
      .setVisible(false);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.keys = this.input.keyboard.addKeys('W,A,S,D,R');
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      if (Phaser.Input.Keyboard.JustDown(this.keys.R)) {
        this.restart();
      }
      return;
    }

    // Handle direction input (prevent reversing)
    if (Phaser.Input.Keyboard.JustDown(this.cursors.left) || Phaser.Input.Keyboard.JustDown(this.keys.A)) {
      if (this.direction.x !== 1) this.nextDirection = { x: -1, y: 0 };
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.right) || Phaser.Input.Keyboard.JustDown(this.keys.D)) {
      if (this.direction.x !== -1) this.nextDirection = { x: 1, y: 0 };
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.up) || Phaser.Input.Keyboard.JustDown(this.keys.W)) {
      if (this.direction.y !== 1) this.nextDirection = { x: 0, y: -1 };
    } else if (Phaser.Input.Keyboard.JustDown(this.cursors.down) || Phaser.Input.Keyboard.JustDown(this.keys.S)) {
      if (this.direction.y !== -1) this.nextDirection = { x: 0, y: 1 };
    }

    // Movement timer
    this.moveTimer += _delta;
    if (this.moveTimer >= MOVE_INTERVAL) {
      this.moveTimer -= MOVE_INTERVAL;
      this.moveSnake();
    }
  }

  constructor() {
    super('GameScene');
  }

  

  

  

  moveSnake() {
    // Apply the queued direction
    this.direction = { ...this.nextDirection };

    // Compute new head position
    const head = this.snake[0];
    const newHead = {
      x: head.x + this.direction.x,
      y: head.y + this.direction.y,
    };

    // Check wall collision
    if (
      newHead.x < 0 ||
      newHead.x >= GRID_SIZE ||
      newHead.y < 0 ||
      newHead.y >= GRID_SIZE
    ) {
      this.endGame();
      return;
    }

    // Check self collision (ignore tail if we're about to move and not growing)
    const willEat = newHead.x === this.apple.x && newHead.y === this.apple.y;
    const bodyToCheck = willEat ? this.snake : this.snake.slice(0, -1);
    if (bodyToCheck.some((seg) => seg.x === newHead.x && seg.y === newHead.y)) {
      this.endGame();
      return;
    }

    // Add new head
    this.snake.unshift(newHead);

    // Handle apple
    if (willEat) {
      this.score += SCORE_PER_APPLE;
      this.scoreText.setText(`Score: ${this.score}`);
      this.spawnApple();
      // Do not remove tail -> snake grows
    } else {
      // Remove tail
      this.snake.pop();
    }

    // Update visual rectangles
    this.snake.forEach((seg, index) => {
      const rect = this.snakeRects[index];
      if (rect) {
        rect.setPosition(
          seg.x * TILE_SIZE + TILE_SIZE / 2,
          seg.y * TILE_SIZE + TILE_SIZE / 2
        );
      }
    });

    // If snake fills the board, win (optional)
    if (this.snake.length === GRID_SIZE * GRID_SIZE) {
      this.endGame(true);
    }
  }

  spawnApple() {
    // Find a random empty cell
    let emptyCells = [];
    for (let x = 0; x < GRID_SIZE; x++) {
      for (let y = 0; y < GRID_SIZE; y++) {
        if (!this.snake.some((seg) => seg.x === x && seg.y === y)) {
          emptyCells.push({ x, y });
        }
      }
    }
    if (emptyCells.length === 0) {
      // Board full -> win
      this.endGame(true);
      return;
    }
    const cell = Phaser.Utils.Array.GetRandom(emptyCells);
    this.apple.setPosition(
      cell.x * TILE_SIZE + TILE_SIZE / 2,
      cell.y * TILE_SIZE + TILE_SIZE / 2
    );
    this.apple.x = cell.x;
    this.apple.y = cell.y;
  }

  endGame(isWin = false) {
    this.gameOver = true;
    this.gameOverText.setText(isWin ? 'YOU WIN!' : 'GAME OVER');
    this.gameOverText.setVisible(true);
    this.restartText.setVisible(true);
  }

  restart() {
    this.gameOver = false;
    this.score = 0;
    this.scoreText.setText(`Score: ${this.score}`);
    this.gameOverText.setVisible(false);
    this.restartText.setVisible(false);

    // Reset snake
    this.snake = [];
    this.snakeRects.forEach((rect) => rect.destroy());
    this.snakeRects = [];
    this.direction = { ...START_DIRECTION };
    this.nextDirection = { ...START_DIRECTION };
    this.moveTimer = 0;

    const startX = Math.floor(GRID_SIZE / 2);
    const startY = Math.floor(GRID_SIZE / 2);
    for (let i = 0; i < INITIAL_SNAKE_LENGTH; i++) {
      this.snake.push({ x: startX - i, y: startY });
    }
    this.snake.forEach((seg) => {
      const rect = this.add.rectangle(
        seg.x * TILE_SIZE + TILE_SIZE / 2,
        seg.y * TILE_SIZE + TILE_SIZE / 2,
        TILE_SIZE - 2,
        TILE_SIZE - 2,
        0x66ccff
      );
      this.snakeRects.push(rect);
    });

    this.spawnApple();
  }
}