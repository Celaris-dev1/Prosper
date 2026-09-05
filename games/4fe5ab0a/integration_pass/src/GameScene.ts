import Phaser from 'phaser';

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
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timerText!: Phaser.GameObjects.Text;
  private remainingTime = 60; // seconds
  private timerEvent!: Phaser.Time.TimerEvent;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  preload(): void {
    // Load simple placeholder graphics
    this.load.image('player', 'assets/player.png');
    this.load.image('coin', 'assets/coin.png');
    this.load.image('bomb', 'assets/bomb.png');
    this.load.image('bg', 'assets/background.png');
    // Load audio (optional)
    this.load.audio('coinSound', 'assets/coin.wav');
    this.load.audio('bombSound', 'assets/bomb.wav');
  }

  create(): void {
    // Background
    this.add.image(400, 300, 'bg');

    // Player sprite with physics
    this.player = this.physics.add.sprite(400, 560, 'player');
    this.player.setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Groups for falling objects
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Collisions
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    // Score UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', {
      fontSize: '20px',
      color: '#ffffff',
    });

    // Timer UI
    this.timerText = this.add.text(600, 16, 'Time: 60', {
      fontSize: '20px',
      color: '#ffffff',
    });

    // Spawn objects periodically
    this.time.addEvent({
      delay: 800,
      callback: this.spawnCoin,
      callbackScope: this,
      loop: true,
    });

    this.time.addEvent({
      delay: 1500,
      callback: this.spawnBomb,
      callbackScope: this,
      loop: true,
    });

    // Countdown timer
    this.timerEvent = this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true,
    });
  }

  update(time: number, delta: number): void {
    if (this.gameOver) {
      return;
    }

    // Horizontal movement
    const speed = 300;
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    // Remove off‑screen coins/bombs
    this.coins.children.iterate((child) => {
      const sprite = child as Phaser.Physics.Arcade.Sprite;
      if (sprite.y > 640) {
        sprite.destroy();
      }
    });
    this.bombs.children.iterate((child) => {
      const sprite = child as Phaser.Physics.Arcade.Sprite;
      if (sprite.y > 640) {
        sprite.destroy();
      }
    });
  }

  private spawnCoin(): void {
    const x = Phaser.Math.Between(50, 750);
    const coin = this.coins.create(x, -50, 'coin') as Phaser.Physics.Arcade.Sprite;
    coin.setVelocityY(200);
    coin.setCollideWorldBounds(false);
  }

  private spawnBomb(): void {
    const x = Phaser.Math.Between(50, 750);
    const bomb = this.bombs.create(x, -50, 'bomb') as Phaser.Physics.Arcade.Sprite;
    bomb.setVelocityY(250);
    bomb.setCollideWorldBounds(false);
  }

  private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject): void {
    (coin as Phaser.Physics.Arcade.Sprite).destroy();
    this.sound.play('coinSound');
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private hitBomb(player: Phaser.GameObjects.GameObject, bomb: Phaser.GameObjects.GameObject): void {
    (bomb as Phaser.Physics.Arcade.Sprite).destroy();
    this.sound.play('bombSound');
    this.endGame();
  }

  private updateTimer(): void {
    if (this.gameOver) {
      return;
    }
    this.remainingTime -= 1;
    this.timerText.setText(`Time: ${this.remainingTime}`);
    if (this.remainingTime <= 0) {
      this.endGame();
    }
  }

  private endGame(): void {
    this.gameOver = true;
    this.player.setTint(0xff0000);
    this.player.setVelocity(0, 0);
    this.add.text(200, 300, 'Game Over', {
      fontSize: '48px',
      color: '#ff0000',
    });
    // Stop spawning
    this.time.removeAllEvents();
  }
}