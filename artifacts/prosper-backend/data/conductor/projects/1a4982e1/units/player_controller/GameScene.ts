import Phaser from 'phaser';

enum PlayerState {
  Idle = 'idle',
  Moving = 'moving',
  Shooting = 'shooting'
}

export class GameScene extends Phaser.Scene {  preload() {
    // Load assets – replace with actual paths if different
    this.load.image('player', 'assets/player.png');
    this.load.image('bullet', 'assets/bullet.png');
    this.load.image('enemy', 'assets/enemy.png');
    this.load.audio('shoot', 'assets/shoot.wav');
  }

  create() {
    // Player sprite
    this.player = this.physics.add.sprite(400, 550, 'player');
    this.player.setCollideWorldBounds(true);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();
    this.fireKey = this.input.keyboard.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    // Bullet group
    this.bullets = this.physics.add.group({
      classType: Phaser.Physics.Arcade.Image,
      maxSize: 30,
      runChildUpdate: true
    });

    // Simple enemy for collision demo
    const enemy = this.physics.add.sprite(400, 100, 'enemy');
    enemy.setVelocity(Phaser.Math.Between(-100, 100), Phaser.Math.Between(20, 60));
    enemy.setCollideWorldBounds(true);
    enemy.setBounce(1);

    // Collision between bullets and enemy
    this.physics.add.overlap(this.bullets, enemy, (bullet, enemy) => {
      bullet.destroy();
      enemy.disableBody(true, true);
      this.score += 10;
      this.scoreText.setText('Score: ' + this.score);
    });

    // UI
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '16px', color: '#fff' });
    this.livesText = this.add.text(10, 30, 'Lives: 3', { fontSize: '16px', color: '#fff' });

    // Camera follows player
    this.cameras.main.startFollow(this.player, true, 0.05, 0.05);
    this.cameras.main.setBounds(0, 0, 800, 600);
  }

  update(_time: number, _delta: number) {
    // Movement handling
    const speed = 300;
    const left = this.cursors.left?.isDown;
    const right = this.cursors.right?.isDown;
    const up = this.cursors.up?.isDown;
    const down = this.cursors.down?.isDown;

    if (left) {
      this.player.setVelocityX(-speed);
    } else if (right) {
      this.player.setVelocityX(speed);
    } else {
      this.player.setVelocityX(0);
    }

    if (up) {
      this.player.setVelocityY(-speed);
    } else if (down) {
      this.player.setVelocityY(speed);
    } else {
      this.player.setVelocityY(0);
    }

    // Update FSM state
    if (left || right || up || down) {
      this.state = PlayerState.Moving;
    } else {
      this.state = PlayerState.Idle;
    }

    // Shooting
    if (this.fireKey.isDown && _time > this.lastFired + this.fireRate) {
      const bullet = this.bullets.get(this.player.x, this.player.y - 20, 'bullet') as Phaser.Physics.Arcade.Image;
      if (bullet) {
        bullet.setActive(true);
        bullet.setVisible(true);
        bullet.body.velocity.y = -500;
        this.sound.play('shoot');
        this.lastFired = _time;
        this.state = PlayerState.Shooting;
      }
    }

    // Clean up off‑screen bullets
    this.bullets.children.each((b) => {
      const bullet = b as Phaser.Physics.Arcade.Image;
      if (bullet.active && bullet.y < -50) {
        bullet.setActive(false);
        bullet.setVisible(false);
        bullet.destroy();
      }
    });
  }

  private player!: Phaser.Physics.Arcade.Sprite;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private fireKey!: Phaser.Input.Keyboard.Key;
  private bullets!: Phaser.Physics.Arcade.Group;
  private lastFired = 0;
  private fireRate = 200; // ms between shots
  private state: PlayerState = PlayerState.Idle;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private lives = 3;
  private livesText!: Phaser.GameObjects.Text;

  constructor() {
    super('GameScene');
  }

  

  

  
}