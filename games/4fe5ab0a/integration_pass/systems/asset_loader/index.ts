import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Generate simple square textures for player, coin, and bomb.
    const createSquare = (color: number) => {
      const gfx = this.add.graphics();
      gfx.fillStyle(color, 1);
      gfx.fillRect(0, 0, 32, 32);
      const key = `square-${color}`;
      gfx.generateTexture(key, 32, 32);
      gfx.destroy();
      return key;
    };
    const playerKey = createSquare(0x66ccff);
    const coinKey = createSquare(0xffff00);
    const bombKey = createSquare(0xff0000);
    this.load.image('player', playerKey);
    this.load.image('coin', coinKey);
    this.load.image('bomb', bombKey);
  }

  create() {
    // World bounds
    this.physics.world.setBounds(0, 0, this.scale.width, this.scale.height);

    // Player sprite
    this.player = this.physics.add.image(this.scale.width / 2, this.scale.height - 50, 'player');
    this.player.setCollideWorldBounds(true);
    this.player.setImmovable(true);

    // Input handling
    this.cursors = this.input.keyboard.createCursorKeys();

    // Groups for falling objects
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Collision handling
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    // UI elements
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.timerText = this.add.text(10, 35, 'Time: 60', { fontSize: '20px', color: '#fff' });

    // Countdown timer
    this.time.addEvent({
      delay: 1000,
      callback: this.tickTimer,
      callbackScope: this,
      loop: true,
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Player movement
    const speed = 200;
    if (this.cursors.left?.isDown) {
      this.player.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    // Spawn falling objects periodically
    this.spawnTimer += _delta;
    if (this.spawnTimer > 800) {
      this.spawnTimer = 0;
      this.spawnFallingObject();
    }
  }

  private player!: Phaser.Types.Physics.Arcade.ImageWithDynamicBody;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timer = 60; // seconds
  private timerText!: Phaser.GameObjects.Text;
  private gameOver = false;
  private spawnTimer = 0;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnFallingObject() {
    const isCoin = Phaser.Math.Between(0, 1) === 0;
    const x = Phaser.Math.Between(20, this.scale.width - 20);
    const texture = isCoin ? 'coin' : 'bomb';
    const group = isCoin ? this.coins : this.bombs;
    const obj = group.create(x, -20, texture) as Phaser.Types.Physics.Arcade.ImageWithDynamicBody;
    obj.setVelocityY(Phaser.Math.Between(100, 200));
    obj.setData('isCoin', isCoin);
  }

  private collectCoin(_player: Phaser.GameObjects.GameObject, coin: Phaser.GameObjects.GameObject) {
    (coin as Phaser.GameObjects.Image).destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private hitBomb(_player: Phaser.GameObjects.GameObject, bomb: Phaser.GameObjects.GameObject) {
    (bomb as Phaser.GameObjects.Image).destroy();
    this.endGame();
  }

  private tickTimer() {
    if (this.gameOver) {
      return;
    }
    this.timer--;
    this.timerText.setText(`Time: ${this.timer}`);
    if (this.timer <= 0) {
      this.endGame();
    }
  }

  private endGame() {
    this.gameOver = true;
    this.player.setVelocity(0);
    this.add
      .text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
        fontSize: '40px',
        color: '#ff0000',
      })
      .setOrigin(0.5);
  }
}