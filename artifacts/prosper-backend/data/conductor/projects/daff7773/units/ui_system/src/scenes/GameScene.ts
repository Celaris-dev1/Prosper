import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Load placeholder graphics; replace with real assets from asset_manifest if available.
    this.load.image('player', 'assets/player.png');
    this.load.image('coin', 'assets/coin.png');
    this.load.image('bomb', 'assets/bomb.png');
    this.load.audio('coinSound', 'assets/coin.wav');
    this.load.audio('bombSound', 'assets/bomb.wav');
  }

  create() {
    // Player
    this.player = this.physics.add.sprite(this.scale.width / 2, this.scale.height - 50, 'player');
    this.player.setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Groups
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Collisions
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    // UI
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#ffffff' });
    this.timerText = this.add.text(this.scale.width - 110, 10, 'Time: 60', { fontSize: '20px', color: '#ffffff' });

    // Timer
    this.timerEvent = this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
      callbackScope: this,
      loop: true
    });

    // Spawning
    this.time.addEvent({
      delay: 800,
      callback: this.spawnCoin,
      callbackScope: this,
      loop: true
    });

    this.time.addEvent({
      delay: 2000,
      callback: this.spawnBomb,
      callbackScope: this,
      loop: true
    });
  }

  update(_time: number, _delta: number) {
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
      if (sprite.y > this.scale.height + 50) {
        sprite.destroy();
      }
    });

    this.bombs.children.iterate((child) => {
      const sprite = child as Phaser.Physics.Arcade.Sprite;
      if (sprite.y > this.scale.height + 50) {
        sprite.destroy();
      }
    });
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timerText!: Phaser.GameObjects.Text;
  private timeLeft = 60; // seconds
  private timerEvent!: Phaser.Time.TimerEvent;
  private gameOver = false;
  private gameOverOverlay!: Phaser.GameObjects.Container;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnCoin() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(50, this.scale.width - 50);
    const coin = this.coins.create(x, -50, 'coin') as Phaser.Physics.Arcade.Sprite;
    coin.setVelocityY(Phaser.Math.Between(100, 200));
    coin.setCollideWorldBounds(false);
  }

  private spawnBomb() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(50, this.scale.width - 50);
    const bomb = this.bombs.create(x, -50, 'bomb') as Phaser.Physics.Arcade.Sprite;
    bomb.setVelocityY(Phaser.Math.Between(150, 250));
    bomb.setCollideWorldBounds(false);
  }

  private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject) {
    (coin as Phaser.Physics.Arcade.Sprite).destroy();
    this.sound.play('coinSound');
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private hitBomb(player: Phaser.GameObjects.GameObject, bomb: Phaser.GameObjects.GameObject) {
    (bomb as Phaser.Physics.Arcade.Sprite).destroy();
    this.sound.play('bombSound');
    this.endGame();
  }

  private updateTimer() {
    if (this.gameOver) return;
    this.timeLeft -= 1;
    this.timerText.setText(`Time: ${this.timeLeft}`);
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }

  private endGame() {
    this.gameOver = true;
    this.player.setVelocity(0, 0);
    this.coins.clear(true, true);
    this.bombs.clear(true, true);
    this.timerEvent.remove(false);

    const overlay = this.add.rectangle(0, 0, this.scale.width, this.scale.height, 0x000000, 0.7)
      .setOrigin(0);
    const text = this.add.text(this.scale.width / 2, this.scale.height / 2,
      `Game Over\nScore: ${this.score}`,
      { fontSize: '32px', color: '#ffffff', align: 'center' })
      .setOrigin(0.5);
    this.gameOverOverlay = this.add.container(0, 0, [overlay, text]);
  }
}