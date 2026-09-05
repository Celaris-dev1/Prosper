import * as Phaser from 'phaser';

interface Bullet extends Phaser.GameObjects.Rectangle {
  speed: number;
}

interface Enemy extends Phaser.GameObjects.Rectangle {
  speed: number;
}

export class CombatSystem {
  private scene: Phaser.Scene;
  private player!: Phaser.GameObjects.Rectangle;
  private bullets: Bullet[] = [];
  private enemies: Enemy[] = [];
  private score = 0;
  private lives = 3;
  private gameOver = false;
  private lastShotTime = 0;
  private fireRate = 200; // ms

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  createPlayer(x: number, y: number) {
    this.player = this.scene.add.rectangle(x, y, 50, 30, 0x66ccff);
    this.scene.physics.add.existing(this.player);
    const body = this.player.body as Phaser.Physics.Arcade.Body;
    body.setCollideWorldBounds(true);
  }

  movePlayer(dx: number) {
    if (this.gameOver) return;
    this.player.x += dx;
    // Clamp to world bounds
    this.player.x = Phaser.Math.Clamp(this.player.x, 25, 775);
  }

  fireBullet() {
    if (this.gameOver) return;
    const now = this.scene.time.now;
    if (now - this.lastShotTime < this.fireRate) return;
    this.lastShotTime = now;

    const bullet = this.scene.add.rectangle(this.player.x, this.player.y - 20, 5, 15, 0xffff00) as Bullet;
    bullet.speed = 500;
    this.scene.physics.add.existing(bullet);
    const body = bullet.body as Phaser.Physics.Arcade.Body;
    body.setVelocityY(-bullet.speed);
    this.bullets.push(bullet);
  }

  spawnEnemy() {
    if (this.gameOver) return;
    const x = Phaser.Math.Between(30, 770);
    const enemy = this.scene.add.rectangle(x, -20, 40, 40, 0xff0000) as Enemy;
    enemy.speed = Phaser.Math.Between(50, 150);
    this.scene.physics.add.existing(enemy);
    const body = enemy.body as Phaser.Physics.Arcade.Body;
    body.setVelocityY(enemy.speed);
    this.enemies.push(enemy);
  }

  update(delta: number) {
    if (this.gameOver) return;

    // Remove off-screen bullets
    this.bullets = this.bullets.filter(b => b.y > -20);
    // Remove off-screen enemies
    this.enemies = this.enemies.filter(e => e.y < 620);

    // Collision: bullets vs enemies
    for (let i = this.bullets.length - 1; i >= 0; i--) {
      const bullet = this.bullets[i];
      for (let j = this.enemies.length - 1; j >= 0; j--) {
        const enemy = this.enemies[j];
        if (Phaser.Geom.Intersects.RectangleToRectangle(bullet.getBounds(), enemy.getBounds())) {
          // Hit
          this.scene.tweens.add({
            targets: enemy,
            alpha: 0,
            duration: 100,
            onComplete: () => enemy.destroy()
          });
          this.enemies.splice(j, 1);
          this.bullets.splice(i, 1);
          bullet.destroy();
          this.score += 10;
          break;
        }
      }
    }

    // Collision: enemies vs player
    for (let i = this.enemies.length - 1; i >= 0; i--) {
      const enemy = this.enemies[i];
      if (Phaser.Geom.Intersects.RectangleToRectangle(enemy.getBounds(), this.player.getBounds())) {
        enemy.destroy();
        this.enemies.splice(i, 1);
        this.lives--;
        if (this.lives <= 0) {
          this.gameOver = true;
          this.player.destroy();
        }
      }
    }
  }

  getScore() { return this.score; }
  getLives() { return this.lives; }
  isGameOver() { return this.gameOver; }
}