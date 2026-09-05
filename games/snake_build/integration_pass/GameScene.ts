import Phaser from 'phaser';
import { SnakeGame } from '../core_gameplay';
import { UIManager } from '../ui_system';
import { TILE_SIZE, GRID_SIZE, APPLE_KEY, SNAKE_HEAD_KEY, SNAKE_BODY_KEY } from '../asset_manifest';
import { COLORS } from '../design_subagent';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('hint_snake_head', 'asset_manifest/assets/downloaded/hint_snake_head/WinScreen.png');
    this.load.image('hint_snake_body', 'asset_manifest/assets/downloaded/hint_snake_body/SneckoCreature_0.PNG');
    this.load.image('hint_apple', 'asset_manifest/assets/downloaded/hint_apple/sprite_0.png');
    this.load.image('hint_background_tile', 'asset_manifest/assets/downloaded/hint_background_tile/dirt-tiles.png');
    this.load.image('hint_grid_overlay', 'asset_manifest/assets/downloaded/hint_grid_overlay/gms_16autotile_template.png');
  }

  create() {
    this.snakeGame = new SnakeGame(GRID_SIZE, TILE_SIZE);
    this.uiManager = new UIManager(this);
    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = {
      up: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
      down: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S),
      left: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A),
      right: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D),
    };
    this.snakeGraphics = this.add.graphics();
    this.appleGraphics = this.add.graphics();
    this.lastMoveTime = 0;
    this.draw();
  }

  update(_time: number, _delta: number) {
    // Handle input
    if (this.cursors.left.isDown || this.wasd.left.isDown) {
      this.snakeGame.setDirection('left');
    } else if (this.cursors.right.isDown || this.wasd.right.isDown) {
      this.snakeGame.setDirection('right');
    } else if (this.cursors.up.isDown || this.wasd.up.isDown) {
      this.snakeGame.setDirection('up');
    } else if (this.cursors.down.isDown || this.wasd.down.isDown) {
      this.snakeGame.setDirection('down');
    }

    // Move at fixed interval
    if (_time - this.lastMoveTime > this.moveInterval) {
      this.snakeGame.move();
      this.lastMoveTime = _time;
      this.draw();
      this.uiManager.updateScore(this.snakeGame.getScore());
      if (this.snakeGame.isGameOver()) {
        this.uiManager.showGameOver();
        this.scene.pause();
      }
    }
  }

  private snakeGame!: SnakeGame;
  private uiManager!: UIManager;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private wasd!: { up: Phaser.Input.Keyboard.Key; down: Phaser.Input.Keyboard.Key; left: Phaser.Input.Keyboard.Key; right: Phaser.Input.Keyboard.Key };
  private snakeGraphics!: Phaser.GameObjects.Graphics;
  private appleGraphics!: Phaser.GameObjects.Graphics;
  private lastMoveTime = 0;
  private moveInterval = 150; // ms

  constructor() {
    super('GameScene');
  }

  

  

  

  private draw() {
    this.snakeGraphics.clear();
    this.appleGraphics.clear();

    // Draw apple
    const apple = this.snakeGame.getApple();
    if (apple) {
      this.appleGraphics.fillStyle(COLORS.apple, 1);
      this.appleGraphics.fillRect(apple.x * TILE_SIZE, apple.y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
    }

    // Draw snake
    const snake = this.snakeGame.getSnake();
    snake.forEach((segment, index) => {
      const color = index === 0 ? COLORS.snakeHead : COLORS.snakeBody;
      this.snakeGraphics.fillStyle(color, 1);
      this.snakeGraphics.fillRect(segment.x * TILE_SIZE, segment.y * TILE_SIZE, TILE_SIZE, TILE_SIZE);
    });
  }
}