import Phaser from 'phaser';
import { HUD } from '../ui/HUD.js';

export class GameScene extends Phaser.Scene {
  private player!: Phaser.Physics.Arcade.Sprite;
  private ground!: Phaser.GameObjects.Rectangle;
  private obstacles!: Phaser.Physics.Arcade.Group;
  private coins!: Phaser.Physics.Arcade.Group;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private hud!: HUD;
  private speed = 300;
  private score = 0;
  private distance = 0;
  private isGameOver = false;
  private obstacleTimer!: Phaser.Time.TimerEvent;
  private coinTimer!: Phaser.Time.TimerEvent;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // Procedurally generate all textures so the scene runs with zero external assets.
    this.textures.generate('player', {
      data: [
        '.....',
        '..1..',
        '.111.',
        '11111',
        '..1..',
        '.1.1.'
      ],
      pixelWidth: 16
    });
    this.textures.generate('obstacle', {
      data: [
        '.2.',
        '.2.',
        '.2.',
        '.2.',
        '222'
      ],
      pixelWidth: 16
    });
    this.textures.generate('coin', {
      data: [
        '..5..',
        '.555.',
        '55555',
        '.555.',
        '..5..'
      ],
      pixelWidth: 12
    });
    this.textures.generate('ground', {
      data: [
        '33333',
        '33333'
      ],
      pixelWidth: 16
    });
  }

  create(): void {
    this.speed = 300;
    this.score = 0;
    this.distance = 0;
    this.isGameOver = false;

    this.cursors = this.input.keyboard!.createCursorKeys();

    // Ground
    this.ground = this.add.rectangle(
      this.scale.width / 2,
      this.scale.height - 20,
      this.scale.width,
      40,
      0x4a7c59
    );
    this.physics.add.existing(this.ground, true);

    // Player
    this.player = this.physics.add.sprite(80, this.scale.height - 120, 'player');
    this.player.setCollideWorldBounds(true);
    this.physics.add.collider(this.player, this.ground);

    // Obstacles
    this.obstacles = this.physics.add.group();
    this.physics.add.collider(this.player, this.obstacles, this.hitObstacle, undefined, this);

    // Coins
    this.coins = this.physics.add.group();
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);

    // HUD
    this.hud = new HUD(this, 0, 0);
    this.add.existing(this.hud);
    this.hud.setScore(0);
    this.hud.setDistance(0);

    // Spawners
    this.obstacleTimer = this.time.addEvent({
      delay: 1400,
      loop: true,
      callback: this.spawnObstacle,
      callbackScope: this
    });
    this.coinTimer = this.time.addEvent({
      delay: 900,
      loop: true,
      callback: this.spawnCoin,
      callbackScope: this
    });

    // Initial spawns
    this.spawnObstacle();
    this.spawnCoin();
  }

  update(_time: number, delta: number): void {
    if (this.isGameOver) {
      return;
    }

    // Speed ramps up over time.
    this.speed = Math.min(this.speed + delta * 0.02, 850);

    // Move obstacles and coins leftward.
    this.obstacles.children.each((child) => {
      const obs = child as Phaser.Physics.Arcade.Sprite;
      obs.setVelocityX(-this.speed);
      if (obs.x < -60) {
        obs.destroy();
      }
      return true;
    });
    this.coins.children.each((child) => {
      const coin = child as Phaser.Physics.Arcade.Sprite;
      coin.setVelocityX(-this.speed);
      if (coin.x < -60) {
        coin.destroy();
      }
      return true;
    });

    // Jump on space / up arrow.
    const jumpPressed = this.cursors.space.isDown || this.cursors.up.isDown;
    if (jumpPressed && this.player.body!.blocked.down) {
      this.player.setVelocityY(-460);
    }

    // Distance score.
    this.distance += (this.speed * delta) / 1000;
    this.hud.setDistance(Math.floor(this.distance));
  }

  private spawnObstacle(): void {
    const x = this.scale.width + 60;
    const y = this.scale.height - 60;
    const obs = this.obstacles.create(x, y, 'obstacle') as Phaser.Physics.Arcade.Sprite;
    obs.setVelocityX(-this.speed);
    obs.setImmovable(true);
  }

  private spawnCoin(): void {
    const x = this.scale.width + 60;
    const y = Phaser.Math.Between(140, this.scale.height - 140);
    const coin = this.coins.create(x, y, 'coin') as Phaser.Physics.Arcade.Sprite;
    coin.setVelocityX(-this.speed);
  }

  private collectCoin(_player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject): void {
    this.score += 10;
    this.hud.setScore(this.score);
    coin.destroy();
  }

  private hitObstacle(): void {
    if (this.isGameOver) {
      return;
    }
    this.isGameOver = true;
    this.physics.pause();
    this.obstacleTimer.remove();
    this.coinTimer.remove();
    this.hud.showGameOver(this.score, Math.floor(this.distance));
    this.time.delayedCall(1600, () => {
      this.scene.start('GameOverScene', {
        score: this.score,
        distance: Math.floor(this.distance)
      });
    });
  }
}