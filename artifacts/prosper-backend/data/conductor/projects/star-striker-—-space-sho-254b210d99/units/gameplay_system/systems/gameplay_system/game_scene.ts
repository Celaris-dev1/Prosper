import Phaser from 'phaser';
import { Spaceship } from './spaceship';
import { EnemyAI, Enemy } from './enemy_ai';

export class GameScene extends Phaser.Scene {
  private spaceship!: Spaceship;
  private enemyAI!: EnemyAI;
  private cursors!: Phaser.Types.Input.Keyboard.CursorKeys;
  private wasd!: { [key: string]: Phaser.Input.Keyboard.Key };
  private spaceKey!: Phaser.Input.Keyboard.Key;
  private bullets: Phaser.GameObjects.Rectangle[] = [];
  private score: number = 0;
  private scoreText!: Phaser.GameObjects.Text;
  private livesText!: Phaser.GameObjects.Text;
  private shieldText!: Phaser.GameObjects.Text;
  private gameOver: boolean = false;

  constructor() {
    super('GameScene');
  }

  create() {
    this.spaceship = new Spaceship({
      scene: this,
      x: this.cameras.main.width / 2,
      y: this.cameras.main.height - 50,
    });

    this.enemyAI = new EnemyAI(this);

    this.cursors = this.input.keyboard!.createCursorKeys();
    this.wasd = {
      W: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.W),
      A: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.A),
      S: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.S),
      D: this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.D),
    };
    this.spaceKey = this.input.keyboard!.addKey(Phaser.Input.Keyboard.KeyCodes.SPACE);

    this.scoreText = this.add.text(10, 10, 'Score: 0', { fontSize: '20px', color: '#ffffff' });
    this.livesText = this.add.text(10, 40, 'Lives: 3', { fontSize: '20px', color: '#ffffff' });
    this.shieldText = this.add.text(10, 70, 'Shield: OFF', { fontSize: '20px', color: '#ffffff' });

    // Collision detection
    this.physics.add.overlap(this.bullets, this.enemyAI.getEnemies(), this.handleBulletEnemyCollision as any, undefined, this);
    this.physics.add.overlap(this.spaceship, this.enemyAI.getEnemies(), this.handleShipEnemyCollision as any, undefined, this);
  }

  update(time: number, delta: number) {
    if (this.gameOver) return;

    let moveX = 0;
    let moveY = 0;
    if (this.cursors.left.isDown || this.wasd.A.isDown) moveX = -1;
    if (this.cursors.right.isDown || this.wasd.D.isDown) moveX = 1;
    if (this.cursors.up.isDown || this.wasd.W.isDown) moveY = -1;
    if (this.cursors.down.isDown || this.wasd.S.isDown) moveY = 1;

    if (moveX !== 0 && moveY !== 0) {
      const factor = 1 / Math.sqrt(2);
      moveX *= factor;
      moveY *= factor;
    }

    this.spaceship.move({ x: moveX, y: moveY }, delta / 1000);

    if (this.spaceKey.isDown) {
      const bullet = this.spaceship.fire(time);
      if (bullet) {
        this.bullets.push(bullet);
      }
    }

    this.enemyAI.update(time, delta);

    for (let i = this.bullets.length - 1; i >= 0; i--) {
      const bullet = this.bullets[i];
      if (bullet.y < -20) {
        bullet.destroy();
        this.bullets.splice(i, 1);
      }
    }

    this.scoreText.setText(`Score: ${this.score}`);
    this.livesText.setText(`Lives: ${this.spaceship.lives}`);
    this.shieldText.setText(`Shield: ${this.spaceship.shield ? 'ON' : 'OFF'}`);
  }

  private handleBulletEnemyCollision(bullet: Phaser.GameObjects.Rectangle, enemy: Enemy) {
    bullet.destroy();
    const bulletIndex = this.bullets.indexOf(bullet);
    if (bulletIndex !== -1) this.bullets.splice(bulletIndex, 1);

    if (enemy.takeDamage(1)) {
      this.score += enemy.scoreValue;
      this.enemyAI.removeEnemy(enemy);
    }
  }

  private handleShipEnemyCollision(ship: Spaceship, enemy: Enemy) {
    const dead = ship.takeDamage();
    this.enemyAI.removeEnemy(enemy);
    if (dead) {
      this.gameOver = true;
      this.scene.restart();
    }
  }
}