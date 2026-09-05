import Phaser from 'phaser';
import { UIManager } from '../ui_system/UIManager';
import { ObjectSpawner } from '../core_gameplay/ObjectSpawner';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Create player
    this.player = this.add.rectangle(400, 550, 50, 50, 0x66ccff);
    this.physics.add.existing(this.player);
    const playerBody = this.player.body as Phaser.Physics.Arcade.Body;
    playerBody.setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // UI Manager
    this.uiManager = new UIManager(this);
    this.uiManager.init();

    // Object Spawner
    this.objectSpawner = new ObjectSpawner(this);
    this.objectSpawner.start();

    // Timer
    this.timerEvent = this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true
    });

    // Collision detection
    this.physics.add.overlap(this.player, this.objectSpawner.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.objectSpawner.bombs, this.hitBomb, undefined, this);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // Move player
    const speed = 300;
    const playerBody = this.player.body as Phaser.Physics.Arcade.Body;
    if (this.cursors.left.isDown) {
      playerBody.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      playerBody.setVelocityX(speed);
    } else {
      playerBody.setVelocityX(0);
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private gameOver = false;
  private timerEvent!: Phaser.Time.TimerEvent;
  private timeLeft = 60;
  private uiManager!: UIManager;
  private objectSpawner!: ObjectSpawner;

  constructor() {
    super('GameScene');
  }

  

  

  

  private updateTimer() {
    this.timeLeft--;
    this.uiManager.updateTimer(this.timeLeft);
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }

  private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject) {
    this.score += 10;
    this.uiManager.updateScore(this.score);
    coin.destroy();
  }

  private hitBomb(player: Phaser.GameObjects.GameObject, bomb: Phaser.GameObjects.GameObject) {
    this.endGame();
  }

  private endGame() {
    this.gameOver = true;
    this.timerEvent.remove();
    this.objectSpawner.stop();
    this.uiManager.showGameOver(this.score);
    this.physics.pause();
  }
}