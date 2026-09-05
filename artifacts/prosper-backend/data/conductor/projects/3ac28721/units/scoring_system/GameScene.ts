import { Scene, Input, Physics } from 'phaser';
import { ScoreManager, Lives, Events, UI } from './systems/scoring';

export class GameScene extends Scene {
  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private scoreManager!: ScoreManager;
  private lives!: Lives;
  private events!: Events;
  private ui!: UI;
  private coins!: Phaser.GameObjects.Group;
  private hazards!: Phaser.GameObjects.Group;
  private gameOverFlag: boolean = false;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // No external assets; using primitive shapes for simplicity.
    // Could load sprites here if needed.
  }

  create(): void {
    // Initialize scoring system
    this.events = new Events();
    this.scoreManager = new ScoreManager(this.events);
    this.lives = new Lives(3, this.events);
    this.ui = new UI(this, this.scoreManager, this.lives, this.events);

    // Player
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Coins group
    this.coins = this.physics.add.group();
    for (let i = 0; i < 5; i++) {
      const coin = this.add.rectangle(200 + i * 120, 400, 20, 20, 0xffd700);
      this.coins.add(coin);
      this.physics.add.existing(coin);
    }

    // Hazards group
    this.hazards = this.physics.add.group();
    const hazard = this.add.rectangle(400, 500, 40, 40, 0xff0000);
    this.hazards.add(hazard);
    this.physics.add.existing(hazard);

    // Collisions
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.hazards, this.hitHazard, undefined, this);

    // Game over event
    this.events.on('gameover', () => {
      this.gameOverFlag = true;
      this.ui.showGameOver();
    });
  }

  update(time: number, delta: number): void {
    if (this.gameOverFlag) return;

    const body = this.player.body as Phaser.Physics.Arcade.Body;
    const speed = 200;
    if (this.cursors.left.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }

    if (this.cursors.up.isDown && body.blocked.down) {
      body.setVelocityY(-400);
    }

    // Keep UI updated
    this.ui.update();
  }

  private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject): void {
    const coinRect = coin as Phaser.GameObjects.Rectangle;
    coinRect.destroy();
    this.scoreManager.addScore(10);
  }

  private hitHazard(player: Phaser.GameObjects.GameObject, hazard: Phaser.GameObjects.GameObject): void {
    this.lives.decrement();
    // Reset player position
    this.player.setPosition(100, 300);
  }
}