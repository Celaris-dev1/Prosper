import Phaser from 'phaser';
import { GameEngine } from 'core_gameplay';
import { UI } from 'ui_system';
import { ASSETS } from 'asset_manifest';
import { COLORS } from 'design_subagent';

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets using manifest keys
    this.load.image('ball', ASSETS.ball);
    this.load.image('paddle', ASSETS.paddle);
    this.load.image('brick', ASSETS.brick);
    this.load.image('background', ASSETS.background);
    // Load audio if any
    this.load.audio('bounce', ASSETS.bounceSound);
    this.load.audio('break', ASSETS.breakSound);
  }

  create() {
    // Set background
    this.add.image(0, 0, 'background').setOrigin(0, 0);

    // Initialize engine and UI
    this.engine = new GameEngine(this);
    this.ui = new UI(this);

    // Bind input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score text
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '32px',
      color: COLORS.text,
    });

    // Set up event listeners from engine
    this.engine.onScoreChange((score: number) => {
      this.scoreText.setText(`Score: ${score}`);
      this.ui.updateScore(score);
    });
    this.engine.onGameOver(() => {
      this.ui.showGameOver();
    });
    this.engine.onWin(() => {
      this.ui.showWin();
    });
  }

  update(_time: number, _delta: number) {
    // Poll input and move paddle
    if (this.cursors.left.isDown) {
      this.engine.movePaddle(-1);
    } else if (this.cursors.right.isDown) {
      this.engine.movePaddle(1);
    } else {
      this.engine.movePaddle(0);
    }

    // Update engine
    this.engine.update(_delta);

    // Check game state
    if (this.engine.isGameOver() || this.engine.isWin()) {
      // Optionally stop input or restart
      this.input.keyboard.enabled = false;
    }
  }

  private engine!: GameEngine;
  private ui!: UI;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private scoreText!: Phaser.GameObjects.Text;

  constructor() {
    super('GameScene');
  }

  

  

  
}