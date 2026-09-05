import Phaser from 'phaser';

/**
 * Simple enemy AI demo:
 * - Player is a blue rectangle controlled with arrow keys.
 * - One enemy (red) patrols horizontally between two points.
 * - Enemy detects player within aggroRadius and chases.
 * - When enemy touches player, game over.
 */
export class GameScene extends Phaser.Scene {  preload() {
    // Deterministic scaffold (v1.txt §1.2). Replace with real asset loads.
    // Example: this.load.image('player', 'assets/player.png');
  }

  create() {
    const { width, height } = this.scale;

    // Player
    this.player = this.add.rectangle(100, height - 100, 32, 32, 0x66ccff);
    this.physics.add.existing(this.player);
    (this.player.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);

    // Enemy
    this.enemy = this.add.rectangle(this.patrolBounds.right, height - 100, 32, 32, 0xff4444);
    this.physics.add.existing(this.enemy);
    (this.enemy.body as Phaser.Physics.Arcade.Body).setCollideWorldBounds(true);
    (this.enemy.body as Phaser.Physics.Arcade.Body).setVelocityX(-this.enemySpeed);

    // Input
    this.cursors = this.input.keyboard.createCursorKeys();

    // Score display
    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#ffffff' });

    // Simple world bounds
    this.physics.world.setBounds(0, 0, width, height);
  }

  update(_time: number, _delta: number) {
    if (this.gameOver) return;

    // ---- PLAYER MOVEMENT ----
    const speed = 200;
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setVelocity(0);

    if (this.cursors.left?.isDown) {
      body.setVelocityX(-speed);
    } else if (this.cursors.right?.isDown) {
      body.setVelocityX(speed);
    }

    if (this.cursors.up?.isDown) {
      body.setVelocityY(-speed);
    } else if (this.cursors.down?.isDown) {
      body.setVelocityY(speed);
    }

    // ---- ENEMY AI ----
    const enemyBody = this.enemy.body as Phaser.Physics.Arcade.Body;
    const distanceToPlayer = Phaser.Math.Distance.Between(
      this.enemy.x, this.enemy.y,
      this.player.x, this.player.y
    );

    if (distanceToPlayer <= this.aggroRadius) {
      // Chase player
      const angle = Phaser.Math.Angle.Between(this.enemy.x, this.enemy.y, this.player.x, this.player.y);
      enemyBody.setVelocity(
        Math.cos(angle) * this.enemySpeed,
        Math.sin(angle) * this.enemySpeed
      );
    } else {
      // Patrol horizontally
      if (this.enemy.x <= this.patrolBounds.left) {
        enemyBody.setVelocityX(this.enemySpeed);
      } else if (this.enemy.x >= this.patrolBounds.right) {
        enemyBody.setVelocityX(-this.enemySpeed);
      }
    }

    // ---- COLLISION / GAME OVER ----
    if (Phaser.Geom.Intersects.RectangleToRectangle(this.player.getBounds(), this.enemy.getBounds())) {
      this.gameOver = true;
      this.add.text(this.scale.width / 2, this.scale.height / 2, 'Game Over', {
        fontSize: '48px',
        color: '#ff0000'
      }).setOrigin(0.5);
    }

    // Simple scoring: survive time
    this.score = Math.floor(time / 1000);
    this.scoreText.setText(`Score: ${this.score}`);
  }

  private player!: Phaser.GameObjects.Rectangle;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private enemy!: Phaser.GameObjects.Rectangle;
  private enemySpeed = 80;
  private patrolBounds = { left: 100, right: 700 };
  private aggroRadius = 150;
  private gameOver = false;
  private score = 0;
  private scoreText!: Phaser.GameObjects.Text;

  constructor() {
    super('GameScene');
  }

  

  

  
}