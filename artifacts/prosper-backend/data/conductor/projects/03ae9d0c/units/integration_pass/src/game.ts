import Phaser from 'phaser';
import { Config } from '../../core_config';
import { Snake } from '../../snake_logic';
import { CollisionSystem } from '../../collision_system';
import { FoodSystem } from '../../food_system';
import { ScoreManager } from '../../score_difficulty';
import { TimerManager } from '../../timer_levels';
import { InputHandler } from '../../input_handler';
import { UIManager } from '../../ui_manager';
import { UISystem } from '../../ui_system';

export class GameScene extends Phaser.Scene {
  private snake!: Snake;
  private collisionSystem!: CollisionSystem;
  private foodSystem!: FoodSystem;
  private scoreManager!: ScoreManager;
  private timerManager!: TimerManager;
  private inputHandler!: InputHandler;
  private uiManager!: UIManager;
  private uiSystem!: UISystem;

  constructor() {
    super('GameScene');
  }

  create() {
    // Initialize all systems with the scene context
    this.snake = new Snake(this);
    this.collisionSystem = new CollisionSystem(this);
    this.foodSystem = new FoodSystem(this);
    this.scoreManager = new ScoreManager(this);
    this.timerManager = new TimerManager(this);
    this.inputHandler = new InputHandler(this);
    this.uiManager = new UIManager(this);
    this.uiSystem = new UISystem(this);

    // Setup each system
    this.snake.create();
    this.foodSystem.create();
    this.uiManager.create();
    this.uiSystem.create();

    // Start the level timer
    this.timerManager.start();

    // Bind game over event
    this.events.on('gameover', this.handleGameOver, this);
  }

  update(time: number, delta: number) {
    // Update input first
    this.inputHandler.update();

    // Update snake movement
    this.snake.update();

    // Check collisions (walls, self, food)
    this.collisionSystem.check(this.snake, this.foodSystem);

    // Update food spawning
    this.foodSystem.update();

    // Update score and difficulty
    this.scoreManager.update();

    // Update timer and level progression
    this.timerManager.update(delta);

    // Update UI elements
    this.uiManager.update();
    this.uiSystem.update();
  }

  private handleGameOver() {
    this.scene.restart();
  }
}