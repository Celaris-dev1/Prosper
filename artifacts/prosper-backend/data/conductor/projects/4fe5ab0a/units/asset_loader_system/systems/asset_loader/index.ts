import Phaser from 'phaser';
import { ASSET_KEYS } from './constants.js';
import { loadGameAssets } from './loaders.js';

/**
 * Main game scene that uses the asset loader system.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Deterministic scaffold (v1.txt §1.2). Replace with scene wiring.
    // Example: this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    //          this.cursors = this.input.keyboard.createCursorKeys();
    //          this.gameOver = false;
  }

  update(_time: number, _delta: number) {
    // Deterministic scaffold (v1.txt §1.2). Replace with per-frame logic.
    // The body MUST do real work — input polling, movement, collision, scoring,
    // or wired helper calls. An empty body is rejected at merge as a dead stub.
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timerEvent!: Phaser.Time.TimerEvent;
  private timeLeft = 60;
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  /** Load assets using the dedicated loader with fallback handling. */
  preload(): void {
    loadGameAssets(this).catch((e) => {
      console.error('Failed to load assets:', e);
    });
  }

  /** Set up the game objects, UI, and input bindings. */
  create(): void {
    // Simple background
    this.add.rectangle(400, 300, 800, 600, 0x222222);

    // Player sprite
    this.player = this.physics.add.sprite(400, 560, ASSET_KEYS.PLAYER);
    this.player.setCollideWorldBounds(true);

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();

    // UI
    this.scoreText = this.add.text(10, 10, 'Score: 0  Time: 60', {
      fontSize: '20px',
      color: '#ffffff',
    });

    // Timer
    this.timerEvent = this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true,
    });

    // Groups for falling objects
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Collisions
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);
  }

  /** Main game loop – handles input, spawning, and cleanup. */
  update(time: number, delta: number): void {
    if (this.gameOver) {
      return;
    }

    // ----- Player movement -----
    const speed = 300;
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    // ----- Spawn coins -----
    if (Phaser.Math.Between(0, 1000) < 10) {
      const x = Phaser.Math.Between(50, 750);
      const coin = this.coins.create(x, 0, ASSET_KEYS.COIN) as Phaser.Physics.Arcade.Image;
      coin.setVelocityY(200);
    }

    // ----- Spawn bombs -----
    if (Phaser.Math.Between(0, 1000) < 5) {
      const x = Phaser.Math.Between(50, 750);
      const bomb = this.bombs.create(x, 0, ASSET_KEYS.BOMB) as Phaser.Physics.Arcade.Image;
      bomb.setVelocityY(250);
    }

    // ----- Cleanup off‑screen objects -----
    this.coins.children.iterate((child) => {
      const sprite = child as Phaser.Physics.Arcade.Image;
      if (sprite && sprite.y > 600) {
        sprite.destroy();
      }
    });
    this.bombs.children.iterate((child) => {
      const sprite = child as Phaser.Physics.Arcade.Image;
      if (sprite && sprite.y > 600) {
        sprite.destroy();
      }
    });
  }

  /** Called when the player collects a coin. */
  private collectCoin(
    player: Phaser.GameObjects.GameObject,
    coin: Phaser.GameObjects.GameObject
  ): void {
    (coin as Phaser.GameObjects.Image).destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}  Time: ${this.timeLeft}`);
  }

  /** Called when the player hits a bomb – ends the game. */
  private hitBomb(
    player: Phaser.GameObjects.GameObject,
    bomb: Phaser.GameObjects.GameObject
  ): void {
    (bomb as Phaser.GameObjects.Image).destroy();
    this.endGame();
  }

  /** Decrements the timer each second and ends the game when time runs out. */
  private updateTimer(): void {
    this.timeLeft -= 1;
    this.scoreText.setText(`Score: ${this.score}  Time: ${this.timeLeft}`);
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }

  /** Handles game‑over state: UI, pause physics, stop timer. */
  private endGame(): void {
    this.gameOver = true;
    this.timerEvent.remove(false);
    this.add.text(200, 300, 'Game Over', {
      fontSize: '48px',
      color: '#ff0000',
    });
    this.physics.pause();
  }
}

/**
 * Bootstraps the Phaser game with the GameScene.
 */
export function bootGame(): void {
  const config: Phaser.Types.Core.GameConfig = {
    type: Phaser.AUTO,
    width: 800,
    height: 600,
    backgroundColor: '#000000',
    parent: 'game-container',
    physics: {
      default: 'arcade',
      arcade: {
        gravity: { y: 0 },
        debug: false,
      },
    },
    scene: [GameScene],
    scale: {
      mode: Phaser.Scale.FIT,
      autoCenter: Phaser.Scale.CENTER_BOTH,
    },
  };
  new Phaser.Game(config);
}