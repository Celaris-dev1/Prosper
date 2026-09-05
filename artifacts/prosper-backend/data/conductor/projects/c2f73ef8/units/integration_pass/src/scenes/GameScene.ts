import Phaser from 'phaser';
import { GRID_SIZE, TILE_SIZE } from '../design_subagent/constants';
import { AssetKeys } from '../asset_manifest/assetKeys';
import { Snake, Apple, GameBoard } from '../core_gameplay/GameLogic';
import { UIManager } from '../ui_system/UIManager';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets from the asset manifest
    this.load.image(AssetKeys.SNAKE_BODY, 'assets/snake-body.png');
    this.load.image(AssetKeys.APPLE, 'assets/apple.png');
    this.load.image(AssetKeys.BACKGROUND, 'assets/background.png');
  }

  create() {
    // Initialize game board
    this.board = new GameBoard(this, GRID_SIZE, TILE_SIZE);
    this.board.createBackground();

    // Initialize snake and apple
    this.snake = new Snake(this, GRID_SIZE, TILE_SIZE);
    this.apple = new Apple(this, GRID_SIZE, TILE_SIZE);

    // Place initial apple
    this.apple.spawn(this.board.getRandomEmptyCell());

    // Set up input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.wasd = {
      up: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.W),
      down: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.S),
      left: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.A),
      right: this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.D),
    };

    // UI
    this.ui = new UIManager(this);
    this.ui.updateScore(this.score);

    // Movement timer
    this.moveTimer = this.time.addEvent({
      delay: 200,
      callback: this.moveSnake,
      callbackScope: this,
      loop: true,
    });

    // Game over flag
    this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Poll input and change direction
    if (this.cursors.left.isDown || this.wasd.left.isDown) {
      this.snake.setDirection('left');
    } else if (this.cursors.right.isDown || this.wasd.right.isDown) {
      this.snake.setDirection('right');
    } else if (this.cursors.up.isDown || this.wasd.up.isDown) {
      this.snake.setDirection('up');
    } else if (this.cursors.down.isDown || this.wasd.down.isDown) {
      this.snake.setDirection('down');
    }

    // Update UI if score changed
    if (this.snake.getScore() !== this.score) {
      this.score = this.snake.getScore();
      this.ui.updateScore(this.score);
    }
  }

  private snake!: Snake;
  private apple!: Apple;
  private board!: GameBoard;
  private ui!: UIManager;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private wasd!: {
    up: Phaser.Input.Keyboard.Key;
    down: Phaser.Input.Keyboard.Key;
    left: Phaser.Input.Keyboard.Key;
    right: Phaser.Input.Keyboard.Key;
  };
  private moveTimer!: Phaser.Time.TimerEvent;
  private score: number = 0;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private moveSnake() {
    if (this.gameOver) return;

    this.snake.move();

    // Check collision with apple
    if (this.snake.head().equals(this.apple.getPosition())) {
      this.snake.grow();
      this.apple.spawn(this.board.getRandomEmptyCell());
      this.score += 10;
      this.ui.updateScore(this.score);
    }

    // Check wall collision
    if (this.snake.isOutOfBounds(GRID_SIZE)) {
      this.endGame();
      return;
    }

    // Check self collision
    if (this.snake.isSelfColliding()) {
      this.endGame();
      return;
    }
  }

  private endGame() {
    this.gameOver = true;
    this.moveTimer.remove();
    this.ui.showGameOver(this.score);
  }
}