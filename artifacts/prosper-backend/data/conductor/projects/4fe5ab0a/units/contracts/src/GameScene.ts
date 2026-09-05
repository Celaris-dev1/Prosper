import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    this.load.image('coin', 'assets/coin.png');
    this.load.image('bomb', 'assets/bomb.png');
    this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    this.player = this.physics.add
      .image(width / 2, height - 50, 'player')
      .setCollideWorldBounds(true);

    this.cursors = this.input.keyboard.createCursorKeys();

    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.timerText = this.add.text(width - 110, 10, 'Time: 60', { fontSize: '20px', color: '#fff' });

    this.coins = this.physics.add.group({ classType: Phaser.Physics.Arcade.Image });
    this.bombs = this.physics.add.group({ classType: Phaser.Physics.Arcade.Image });

    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    this.time.addEvent({
      delay: 1000,
      callback: this.updateTimer,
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

    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-200);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(200);
    } else {
      this.player.setVelocityX(0);
    }

    // Remove off‑screen coins and bombs
    this.coins.getChildren().forEach((c) => {
      const coin = c as Phaser.Physics.Arcade.Image;
      if (coin.y > this.scale.height) {
        coin.destroy();
      }
    });
    this.bombs.getChildren().forEach((b) => {
      const bomb = b as Phaser.Physics.Arcade.Image;
      if (bomb.y > this.scale.height) {
        bomb.destroy();
      }
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timer = 60;
  private timerText!: Phaser.GameObjects.Text;
  private gameOver = false;
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnCoin() {
    const x = Phaser.Math.Between(20, this.scale.width - 20);
    const coin = this.coins.create(x, 0, 'coin') as Phaser.Physics.Arcade.Image;
    coin.setVelocityY(150);
    coin.setCollideWorldBounds(false);
  }

  private spawnBomb() {
    const x = Phaser.Math.Between(20, this.scale.width - 20);
    const bomb = this.bombs.create(x, 0, 'bomb') as Phaser.Physics.Arcade.Image;
    bomb.setVelocityY(200);
    bomb.setCollideWorldBounds(false);
  }

  private collectCoin(player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject) {
    (coin as Phaser.Physics.Arcade.Image).destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private hitBomb() {
    this.gameOver = true;
    this.player.setTint(0xff0000);
    this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
      fontSize: '48px',
      color: '#ff0',
    }).setOrigin(0.5);
    this.physics.pause();
  }

  private updateTimer() {
    if (this.gameOver) {
      return;
    }
    this.timer--;
    this.timerText.setText(`Time: ${this.timer}`);
    if (this.timer <= 0) {
      this.gameOver = true;
      this.add.text(this.scale.width / 2, this.scale.height / 2, 'Time Up', {
        fontSize: '48px',
        color: '#0f0',
      }).setOrigin(0.5);
      this.physics.pause();
    }
  }
}