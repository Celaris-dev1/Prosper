import Phaser from 'phaser';

export class GameScene extends Phaser.Scene {  preload() {
    // Generate textures procedurally to avoid external asset dependencies
    this.textures.generate('player', {
      data: ['0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0',
             '0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0'],
      pixelWidth: 2
    });
    // Use a simple colored rectangle for player instead of texture
    // (we'll create it directly in create())
  }

  create() {
    // Player
    this.player = this.add.rectangle(100, 300, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    const playerBody = this.player.body as Phaser.Physics.Arcade.Body;
    playerBody.setCollideWorldBounds(true);
    playerBody.setDrag(500, 500);
    playerBody.setMaxVelocity(300, 300);

    // Input
    this.cursors = this.input.keyboard!.createCursorKeys();

    // Groups
    this.obstacles = this.physics.add.group();
    this.orbs = this.physics.add.group();

    // Collisions
    this.physics.add.overlap(this.player, this.obstacles, this.hitObstacle, undefined, this);
    this.physics.add.overlap(this.player, this.orbs, this.collectOrb, undefined, this);

    // UI
    this.scoreText = this.add.text(16, 16, 'Score: 0', { fontSize: '20px', color: '#fff' });
    this.livesText = this.add.text(16, 48, 'Lives: 3', { fontSize: '20px', color: '#fff' });
    this.gameOverText = this.add.text(400, 300, '', { fontSize: '40px', color: '#ff0000' }).setOrigin(0.5);

    // Timers
    this.obstacleTimer = this.time.addEvent({
      delay: 1000,
      callback: this.spawnObstacle,
      callbackScope: this,
      loop: true
    });
    this.orbTimer = this.time.addEvent({
      delay: 1500,
      callback: this.spawnOrb,
      callbackScope: this,
      loop: true
    });
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) {
      return;
    }

    // Player movement
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    if (this.cursors.left.isDown) {
      body.setAccelerationX(-500);
    } else if (this.cursors.right.isDown) {
      body.setAccelerationX(500);
    } else {
      body.setAccelerationX(0);
    }

    if (this.cursors.up.isDown) {
      body.setAccelerationY(-500);
    } else if (this.cursors.down.isDown) {
      body.setAccelerationY(500);
    } else {
      body.setAccelerationY(0);
    }

    // Remove off-screen obstacles and orbs
    this.obstacles.children.each((child) => {
      const obj = child as Phaser.GameObjects.Rectangle;
      if (obj.x < -50) {
        obj.destroy();
      }
      return true;
    });
    this.orbs.children.each((child) => {
      const obj = child as Phaser.GameObjects.Rectangle;
      if (obj.x < -50) {
        obj.destroy();
      }
      return true;
    });
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private obstacles!: Phaser.Physics.Arcade.Group;
  private orbs!: Phaser.Physics.Arcade.Group;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private gameOverText!: Phaser.GameObjects.Text;
  private score = 0;
  private lives = 3;
  private gameOver = false;
  private obstacleTimer!: Phaser.Time.TimerEvent;
  private orbTimer!: Phaser.Time.TimerEvent;

  constructor() {
    super('GameScene');
  }

  

  

  

  private spawnObstacle() {
    const x = this.scale.width + 50;
    const y = Phaser.Math.Between(50, this.scale.height - 50);
    const obstacle = this.add.rectangle(x, y, 40, 40, 0xff4444);
    this.physics.add.existing(obstacle);
    const body = obstacle.body as Phaser.Physics.Arcade.Body;
    body.setVelocityX(-200);
    this.obstacles.add(obstacle);
  }

  private spawnOrb() {
    const x = this.scale.width + 50;
    const y = Phaser.Math.Between(50, this.scale.height - 50);
    const orb = this.add.rectangle(x, y, 20, 20, 0xffff00);
    this.physics.add.existing(orb);
    const body = orb.body as Phaser.Physics.Arcade.Body;
    body.setVelocityX(-150);
    this.orbs.add(orb);
  }

  private hitObstacle(player: Phaser.GameObjects.GameObject, obstacle: Phaser.GameObjects.GameObject) {
    const obs = obstacle as Phaser.GameObjects.Rectangle;
    obs.destroy();
    this.lives--;
    this.livesText.setText(`Lives: ${this.lives}`);
    if (this.lives <= 0) {
      this.gameOver = true;
      this.gameOverText.setText('GAME OVER\nClick to restart');
      this.input.once('pointerdown', () => {
        this.scene.restart();
      });
    }
  }

  private collectOrb(player: Phaser.GameObjects.GameObject, orb: Phaser.GameObjects.GameObject) {
    const orbObj = orb as Phaser.GameObjects.Rectangle;
    orbObj.destroy();
    this.score += 10;
    this.scoreText.setText(`Score: ${this.score}`);
  }
}