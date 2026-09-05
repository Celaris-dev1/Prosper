import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    // Player
    this.player = this.physics.add.rectangle(400, 560, 40, 40, 0x66ccff);
    this.player.setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score & Timer UI
    this.score = 0;
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.timeLeft = 60;
    this.timerText = this.add.text(650, 10, 'Time: 60', { fontSize: '20px', color: '#fff' });

    // Game Over flag
    this.gameOver = false;

    // Groups for coins and bombs
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Spawn timers
    this.time.addEvent({
      delay: 800,
      callback: this.spawnCoin,
      callbackScope: this,
      loop: true
    });

    this.time.addEvent({
      delay: 1500,
      callback: this.spawnBomb,
      callbackScope: this,
      loop: true
    });

    // Collision handling
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    // Countdown timer
    this.time.addEvent({
      delay: 1000,
      callback: this.tickTimer,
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
    if (this.cursors.left.isDown) {
      this.player.body.setVelocityX(-speed);
    } else if (this.cursors.right.isDown) {
      this.player.body.setVelocityX(speed);
    } else {
      this.player.body.setVelocityX(0);
    }

    // Keep UI updated
    this.timerText.setText('Time: ' + this.timeLeft);
  }

  constructor() {
    super('GameScene');
  }

  

  

  

  spawnCoin() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(20, 780);
    const coin = this.coins.create(x, 0, null);
    coin.setCircle(12);
    coin.setFillStyle(0xffff00);
    coin.body.setVelocityY(200);
    coin.body.setCollideWorldBounds(false);
    coin.body.setSize(24, 24);
    // Use a simple graphics object for visual representation
    const gfx = this.add.graphics();
    gfx.fillStyle(0xffff00, 1);
    gfx.fillCircle(0, 0, 12);
    coin.setTexture(gfx.generateTexture('coinTex' + time, 24, 24));
    gfx.destroy();
  }

  spawnBomb() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(20, 780);
    const bomb = this.bombs.create(x, 0, null);
    bomb.setCircle(12);
    bomb.setFillStyle(0xff0000);
    bomb.body.setVelocityY(250);
    bomb.body.setCollideWorldBounds(false);
    bomb.body.setSize(24, 24);
    const gfx = this.add.graphics();
    gfx.fillStyle(0xff0000, 1);
    gfx.fillCircle(0, 0, 12);
    bomb.setTexture(gfx.generateTexture('bombTex' + time, 24, 24));
    gfx.destroy();
  }

  collectCoin(player, coin) {
    coin.destroy();
    this.score += 10;
    this.scoreText.setText('Score: ' + this.score);
  }

  hitBomb(player, bomb) {
    bomb.destroy();
    this.endGame();
  }

  tickTimer() {
    if (this.gameOver) return;
    this.timeLeft -= 1;
    if (this.timeLeft <= 0) {
      this.endGame();
    }
  }

  endGame() {
    this.gameOver = true;
    this.player.body.setVelocity(0, 0);
    this.add.text(300, 300, 'Game Over', { fontSize: '48px', color: '#ff0000' });
    // Stop spawning
    this.coins.clear(true, true);
    this.bombs.clear(true, true);
  }
}