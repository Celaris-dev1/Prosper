import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Load simple sprite assets for coins and bombs
    this.load.image('coin', 'https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/coin.png');
    this.load.image('bomb', 'https://cdn.jsdelivr.net/gh/photonstorm/phaser3-examples/public/assets/sprites/bomb.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player rectangle with physics
    this.player = this.add.rectangle(width / 2, height - 30, 50, 20, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);
    this.cursors = this.input.keyboard.createCursorKeys();

    // Groups for falling objects
    this.coins = this.physics.add.group();
    this.bombs = this.physics.add.group();

    // Collision handling
    this.physics.add.overlap(this.player, this.coins, this.collectCoin, undefined, this);
    this.physics.add.overlap(this.player, this.bombs, this.hitBomb, undefined, this);

    // UI elements
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.timerText = this.add.text(width - 110, 10, 'Time: 60', { fontSize: '20px', color: '#fff' });

    // Spawn objects periodically
    this.time.addEvent({
      delay: 800,
      callback: this.spawnObjects,
      callbackScope: this,
      loop: true,
    });

    // Countdown timer
    this.time.addEvent({
      delay: 1000,
      callback: () => {
        this.timeLeft--;
        this.timerText.setText(`Time: ${this.timeLeft}`);
        if (this.timeLeft <= 0) {
          this.endGame();
        }
      },
      loop: true,
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    const speed = 300;
    const body = this.player.body as Phaser.Physics.Arcade.Body;

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    } else {
      body.setVelocityX(0);
    }
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private coins!: Phaser.Physics.Arcade.Group;
  private bombs!: Phaser.Physics.Arcade.Group;
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private timerText!: Phaser.GameObjects.Text;
  private timeLeft: number = 60;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnObjects() {
    const { width } = this.scale;
    const x = Phaser.Math.Between(20, width - 20);
    const isCoin = Phaser.Math.Between(0, 1) === 0;
    const texture = isCoin ? 'coin' : 'bomb';
    const group = isCoin ? this.coins : this.bombs;

    const obj = group.create(x, -20, texture) as Phaser.Physics.Arcade.Image;
    obj.setVelocityY(Phaser.Math.Between(100, 200));
    obj.setData('isCoin', isCoin);
    obj.setCollideWorldBounds(false);
    obj.body.checkCollision.up = false;
    obj.body.checkCollision.left = false;
    obj.body.checkCollision.right = false;
    obj.body.checkCollision.down = true;
    obj.body.onWorldBounds = true;

    // Destroy when it leaves the world bounds
    this.physics.world.on('worldbounds', (body: Phaser.Physics.Arcade.Body) => {
      if (body.gameObject === obj) {
        obj.destroy();
      }
    });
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

  private endGame() {
    this.gameOver = true;
    const { width, height } = this.scale;
    this.add.text(width / 2, height / 2, 'Game Over', {
      fontSize: '48px',
      color: '#ff0000',
    }).setOrigin(0.5);
    this.physics.pause();
  }
}