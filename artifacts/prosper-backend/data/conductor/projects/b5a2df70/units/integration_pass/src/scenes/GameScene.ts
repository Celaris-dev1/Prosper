import Phaser from 'phaser';
import { Player } from '@core/gameplay';
import { Obstacle } from '@core/gameplay';
import { GameState } from '@core/gameplay';
import { ScoreDisplay } from '@ui/hud';
import { GameOverScreen } from '@ui/hud';
import { ASSET_KEYS, loadAssets } from '@assets/manifest';
import { GAME_CONFIG } from '@design/config';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Initialize game state
    this.gameState = new GameState();
    this.gameState.reset();

    // Create player
    this.player = new Player(this, GAME_CONFIG.width / 2, GAME_CONFIG.height - 50);
    this.add.existing(this.player);

    // Create obstacles group
    this.obstacles = this.physics.add.group();

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // UI
    this.scoreDisplay = new ScoreDisplay(this, 10, 10);
    this.add.existing(this.scoreDisplay);

    this.gameOverScreen = new GameOverScreen(this);
    this.gameOverScreen.setVisible(false);

    // Collision detection
    this.physics.add.collider(this.player, this.obstacles, this.handleCollision, undefined, this);

    // Spawn obstacles periodically
    this.spawnTimer = this.time.addEvent({
      delay: GAME_CONFIG.spawnInterval,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });

    // Update score over time
    this.time.addEvent({
      delay: 100,
      callback: () => {
        if (!this.gameState.isGameOver) {
          this.gameState.incrementScore(1);
          this.scoreDisplay.updateScore(this.gameState.score);
        }
      },
      loop: true
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameState.isGameOver) {
      return;
    }

    // Player movement
    if (this.cursors.left.isDown) {
      this.player.moveLeft(delta);
    } else if (this.cursors.right.isDown) {
      this.player.moveRight(delta);
    }

    // Update obstacles
    this.obstacles.children.each((obstacle) => {
      const obs = obstacle as Obstacle;
      obs.update(delta);
      if (obs.y > GAME_CONFIG.height + 50) {
        obs.destroy();
      }
      return true;
    }, this);
  }

  private player!: Player;
  private obstacles!: Phaser.Physics.Arcade.Group;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private scoreDisplay!: ScoreDisplay;
  private gameOverScreen!: GameOverScreen;
  private gameState!: GameState;
  private spawnTimer!: Phaser.Time.TimerEvent;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnObstacle() {
    const x = Phaser.Math.Between(20, GAME_CONFIG.width - 20);
    const obstacle = new Obstacle(this, x, -20);
    this.obstacles.add(obstacle);
  }

  private handleCollision(player: Phaser.GameObjects.GameObject, obstacle: Phaser.GameObjects.GameObject) {
    this.gameState.isGameOver = true;
    this.spawnTimer.remove();
    this.gameOverScreen.setVisible(true);
    this.gameOverScreen.setRestartCallback(() => this.restartGame());
  }

  private restartGame() {
    this.scene.restart();
  }
}