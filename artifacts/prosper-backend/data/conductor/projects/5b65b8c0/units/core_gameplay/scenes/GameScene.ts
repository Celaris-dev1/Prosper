import Phaser from 'phaser';

export default class GameScene extends Phaser.Scene {
  private player!: Phaser.Physics.Arcade.Sprite;
  private ground!: Phaser.GameObjects.TileSprite;
  private obstacles!: Phaser.Physics.Arcade.Group;
  private coins!: Phaser.Physics.Arcade.Group;
  private scoreText!: Phaser.GameObjects.Text;
  private distanceText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private restartText!: Phaser.GameObjects.Text;

  private speed = 220;
  private distance = 0;
  private score = 0;
  private isGameOver = false;
  private spawnTimer = 0;
  private coinTimer = 0;
  private readonly groundY = 380;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // Procedurally generate every texture so the game needs no external assets.
    const g = this.make.graphics({ x: 0, y: 0 }, false);

    // Player block.
    g.fillStyle(0x00e5ff, 1);
    g.fillRect(0, 0, 36, 48);
    g.generateTexture('player', 36, 48);

    // Obstacle spike.
    g.clear();
    g.fillStyle(0xff5252, 1);
    g.fillTriangle(0, 40, 20, 0, 40, 40);
    g.generateTexture('obstacle', 40, 40);

    // Coin.
    g.clear();
    g.fillStyle(0xffd740, 1);
    g.fillCircle(14, 14, 12);
    g.generateTexture('coin', 28, 28);

    // Ground strip.
    g.clear();
    g.fillStyle(0x3e3e56, 1);
    g.fillRect(0, 0, 800, 20);
    g.generateTexture('ground', 800, 20);

    g.destroy();
  }

  create(): void {
    this.speed = 220;
    this.distance = 0;
    this.score = 0;
    this.isGameOver = false;
    this.spawnTimer = 0;
    this.coinTimer = 0;

    // Scrolling ground with a static physics body so the player can land on it.
    this.ground = this.add.tileSprite(400, this.groundY + 10, 800, 20, 'ground');
    this.physics.add.existing(this.ground, true);

    // Player.
    this.player = this.physics.add.sprite(120, this.groundY - 24, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setGravityY(1200);

    // Groups.
    this.obstacles = this.physics.add.group();
    this.coins = this.physics.add.group();

    // Collisions / overlaps.
    this.physics.add.collider(this.player, this.ground);
    this.physics.add.collider(this.player, this.obstacles, this.hitObstacle, undefined, this);
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);

    // UI.
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#ffffff' });
    this.distanceText = this.add.text(16, 44, 'Distance: 0m', { fontSize: '20px', color: '#ffffff' });

    this.gameOverText = this.add.text(400, 200, 'GAME OVER', {
      fontSize: '48px',
      color: '#ff5252',
      fontStyle: 'bold'
    }).setOrigin(0.5).setVisible(false);

    this.restartText = this.add.text(400, 260, 'Press SPACE or tap to restart', {
      fontSize: '20px',
      color: '#ffffff'
    }).setOrigin(0.5).setVisible(false);

    // Input.
    this.input.keyboard?.on('keydown-SPACE', this.handleJump, this);
    this.input.keyboard?.on('keydown-R', this.restart, this);
    this.input.on('pointerdown', this.handleJump, this);
  }

  handleJump(): void {
    if (this.isGameOver) {
      this.restart();
      return;
    }
    if (this.player.body?.blocked.down) {
      this.player.setVelocityY(-520);
    }
  }

  restart(): void {
    this.scene.restart();
  }

  hitObstacle(): void {
    if (this.isGameOver) return;
    this.isGameOver = true;
    this.physics.pause();
    this.player.setTint(0xff5252);
    this.gameOverText.setVisible(true);
    this.restartText.setVisible(true);
  }

  collectCoin(_player: any, coin: any): void {
    if (coin.active) {
      coin.disableBody(true, true);
      this.score += 10;
      this.scoreText.setText('Score: ' + this.score);
    }
  }

  spawnObstacle(): void {
    const obs = this.obstacles.create(820, this.groundY - 20, 'obstacle') as Phaser.Physics.Arcade.Sprite;
    obs.setVelocityX(-this.speed);
    obs.setImmovable(true);
  }

  spawnCoin(): void {
    const y = this.groundY - 60 - Math.random() * 60;
    const coin = this.coins.create(820, y, 'coin') as Phaser.Physics.Arcade.Sprite;
    coin.setVelocityX(-this.speed);
  }

  update(_time: number, delta: number): void {
    if (this.isGameOver) return;

    // Difficulty ramps up over time.
    this.speed += delta * 0.01;
    this.distance += delta * 0.01;

    // Scroll the ground.
    this.ground.tilePositionX += this.speed * (delta / 1000);

    // Keep every moving object at the current speed and clean up off-screen ones.
    this.obstacles.getChildren().slice().forEach((child) => {
      const obs = child as Phaser.Physics.Arcade.Sprite;
      obs.setVelocityX(-this.speed);
      if (obs.x < -60) obs.destroy();
    });

    this.coins.getChildren().slice().forEach((child) => {
      const coin = child as Phaser.Physics.Arcade.Sprite;
      coin.setVelocityX(-this.speed);
      if (coin.x < -60) coin.destroy();
    });

    // Spawn obstacles on a shrinking interval.
    this.spawnTimer += delta;
    const interval = Math.max(600, 1600 - this.distance * 0.5);
    if (this.spawnTimer >= interval) {
      this.spawnTimer = 0;
      this.spawnObstacle();
    }

    // Spawn coins periodically.
    this.coinTimer += delta;
    if (this.coinTimer >= 900) {
      this.coinTimer = 0;
      this.spawnCoin();
    }

    // UI.
    this.scoreText.setText('Score: ' + this.score);
    this.distanceText.setText('Distance: ' + Math.floor(this.distance) + 'm');
  }
}