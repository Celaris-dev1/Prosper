import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player – a blue rectangle with arcade physics
    const rect = this.add.rectangle(width / 2, height - 30, 40, 40, 0x66ccff);
    this.physics.add.existing(rect);
    this.player = rect as unknown as Phaser.Types.Physics.Arcade.ImageWithDynamicBody;
    this.player.setCollideWorldBounds(true);
    this.player.body.setVelocityX(0);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Groups for coins and bombs
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Collisions
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    // UI
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.timerText = this.add.text(width - 110, 10, `Time: ${this.timeLeft}`, { fontSize: '20px', color: '#fff' });

    // Timers
    this.time.addEvent({
      delay: 1000,
      callback: this.tickTimer,
      callbackScope: this,
      loop: true,
    });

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
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    const speed = 300;
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }
  }

  private player!: Phaser.Types.Physics.Arcade.ImageWithDynamicBody;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timerText!: Phaser.GameObjects.Text;
  private timeLeft = 60;
  private gameOver = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnCoin() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(20, this.scale.width - 20);
    const coin = this.add.circle(x, -20, 12, 0xffff00);
    this.physics.add.existing(coin);
    const body = coin.body as Phaser.Physics.Arcade.Body;
    body.setVelocityY(200);
    body.setCollideWorldBounds(false);
    this.coins.add(coin);
    // Remove when off‑screen
    body.setAllowGravity(false);
    body.setSize(24, 24);
    body.setCircle(12);
    body.setBounce(0);
    body.setImmovable(true);
    this.time.addEvent({
      delay: 5000,
      callback: () => {
        if (coin.active) {
          coin.destroy();
        }
      },
    });
  }

  private spawnBomb() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(20, this.scale.width - 20);
    const bomb = this.add.circle(x, -20, 15, 0xff0000);
    this.physics.add.existing(bomb);
    const body = bomb.body as Phaser.Physics.Arcade.Body;
    body.setVelocityY(250);
    body.setCollideWorldBounds(false);
    this.bombs.add(bomb);
    body.setAllowGravity(false);
    body.setSize(30, 30);
    body.setCircle(15);
    this.time.addEvent({
      delay: 6000,
      callback: () => {
        if (bomb.active) {
          bomb.destroy();
        }
      },
    });
  }

  private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject) {
    coin.destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private hitBomb(player: Phaser.GameObjects.GameObject, bomb: Phaser.GameObjects.GameObject) {
    bomb.destroy();
    this.endGame();
  }

  private tickTimer() {
    if (this.gameOver) return;
    this.timeLeft--;
    this.timerText.setText(`Time: ${this.timeLeft}`);
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }

  private endGame() {
    this.gameOver = true;
    this.player.setVelocityX(0);
    this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
      fontSize: '48px',
      color: '#ff0000',
    }).setOrigin(0.5);
    // Stop spawning
    this.time.removeAllEvents();
    // Disable existing objects
    this.coins.clear(true, true);
    this.bombs.clear(true, true);
  }
}