import Phaser from 'phaser';
import { GAME_WIDTH, GAME_HEIGHT, ENEMY_BULLET_SPEED, COLORS } from '../utils/Constants.js';

export default class Enemy extends Phaser.Physics.Arcade.Sprite {
  constructor(scene, x, y, type, speed, health) {
    let texture = 'enemy_linear';
    if (type === 'zigzag') texture = 'enemy_zigzag';
    else if (type === 'boss') texture = 'boss';

    super(scene, x, y, texture);
    scene.add.existing(this);
    scene.physics.add.existing(this);

    this.type = type;
    this.speed = speed;
    this.health = health;
    this.maxHealth = health;
    this.lastShot = 0;
    this.shootCooldown = 1500;
    this.direction = 1;
    this.lastTurn = 0;

    if (type === 'boss') {
      this.setScale(2);
      this.shootCooldown = 1000;
    }
  }

  update(time, delta) {
    if (this.type === 'linear') {
      this.y += this.speed * delta / 1000;
      if (this.y > GAME_HEIGHT + 50) this.destroy();
    } else if (this.type === 'zigzag') {
      this.y += this.speed * delta / 1000;
      this.x += this.direction * 50 * delta / 1000;
      if (this.x < 50 || this.x > GAME_WIDTH - 50) {
        this.direction *= -1;
      }
      if (this.y > GAME_HEIGHT + 50) this.destroy();
    } else if (this.type === 'boss') {
      // Boss movement handled in Game scene
    }

    // Enemy shooting (except boss which has custom logic)
    if (this.type !== 'boss' && time > this.lastShot + this.shootCooldown) {
      this.shoot();
      this.lastShot = time;
    }
  }

  shoot() {
    const bullet = this.scene.enemyBullets.create(this.x, this.y + 20, 'enemy_bullet');
    bullet.setVelocityY(ENEMY_BULLET_SPEED);
  }
}