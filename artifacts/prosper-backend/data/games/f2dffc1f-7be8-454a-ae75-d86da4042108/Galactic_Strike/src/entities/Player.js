import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, PLAYER_SPEED, PLAYER_HEALTH, BULLET_SPEED, COLORS } from '../utils/Constants.js';

export default class Player extends Phaser.Physics.Arcade.Sprite {
  constructor(scene, x, y) {
    super(scene, x, y, 'player');
    scene.add.existing(this);
    scene.physics.add.existing(this);

    this.setCollideWorldBounds(true);
    this.setScale(1.5);
    this.health = PLAYER_HEALTH;
    this.invincible = false;
    this.lastShot = 0;
    this.shootCooldown = 200; // ms
  }

  update(cursors, spaceKey, bullets, delta) {
    // Movement
    let velocityX = 0;
    let velocityY = 0;
    if (cursors.left.isDown) velocityX = -PLAYER_SPEED;
    if (cursors.right.isDown) velocityX = PLAYER_SPEED;
    if (cursors.up.isDown) velocityY = -PLAYER_SPEED;
    if (cursors.down.isDown) velocityY = PLAYER_SPEED;

    this.setVelocity(velocityX, velocityY);

    // Shooting
    if (spaceKey.isDown && this.scene.time.now > this.lastShot + this.shootCooldown) {
      this.shoot(bullets);
      this.lastShot = this.scene.time.now;
    }

    // Invincibility flicker
    if (this.invincible) {
      this.alpha = Math.sin(this.scene.time.now / 100) > 0 ? 1 : 0.3;
    } else {
      this.alpha = 1;
    }
  }

  shoot(bullets) {
    const bullet = bullets.create(this.x, this.y - 20, 'bullet');
    bullet.setVelocityY(-BULLET_SPEED);
    bullet.setScale(1.5);
  }

  takeDamage(amount) {
    if (this.invincible) return;
    this.health -= amount;
    if (this.health <= 0) {
      this.health = 0;
    }
  }

  resetHealth() {
    this.health = PLAYER_HEALTH;
  }

  setInvincible(duration) {
    this.invincible = true;
    this.scene.time.delayedCall(duration, () => {
      this.invincible = false;
      this.alpha = 1;
    });
  }
}