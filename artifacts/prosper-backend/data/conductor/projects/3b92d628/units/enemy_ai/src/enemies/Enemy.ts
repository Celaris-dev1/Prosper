import Phaser from 'phaser';

export class Enemy extends Phaser.GameObjects.Rectangle {
  speed: number;
  patrolDistance: number;
  startX: number;
  direction: number;
  aggroRadius: number;
  attackRange: number;
  attackCooldown: number;
  lastAttack: number;
  state: 'patrol' | 'aggro' | 'attack';
  health: number;
  maxHealth: number;

  constructor(scene: Phaser.Scene, x: number, y: number, width: number, height: number, color: number) {
    super(scene, x, y, width, height, color);
    scene.add.existing(this);
    this.speed = 50;
    this.patrolDistance = 100;
    this.startX = x;
    this.direction = 1;
    this.aggroRadius = 150;
    this.attackRange = 30;
    this.attackCooldown = 1000;
    this.lastAttack = 0;
    this.state = 'patrol';
    this.health = 100;
    this.maxHealth = 100;
  }

  update(time: number, delta: number, player: Phaser.GameObjects.Rectangle) {
    const distToPlayer = Phaser.Math.Distance.Between(this.x, this.y, player.x, player.y);
    if (distToPlayer <= this.aggroRadius) {
      this.state = 'aggro';
    } else {
      this.state = 'patrol';
    }

    if (this.state === 'patrol') {
      this.x += this.direction * this.speed * (delta / 1000);
      if (Math.abs(this.x - this.startX) > this.patrolDistance) {
        this.direction *= -1;
      }
    } else if (this.state === 'aggro') {
      const dx = player.x - this.x;
      const dy = player.y - this.y;
      const len = Math.sqrt(dx * dx + dy * dy);
      if (len > 0) {
        this.x += (dx / len) * this.speed * (delta / 1000);
        this.y += (dy / len) * this.speed * (delta / 1000);
      }
      if (distToPlayer <= this.attackRange) {
        this.state = 'attack';
      }
    } else if (this.state === 'attack') {
      if (time - this.lastAttack > this.attackCooldown) {
        this.lastAttack = time;
        // Deal damage to player (simulated)
        console.log('Enemy attacks player');
      }
      if (distToPlayer > this.attackRange) {
        this.state = 'aggro';
      }
    }
  }

  takeDamage(amount: number) {
    this.health -= amount;
    if (this.health <= 0) {
      this.destroy();
    }
  }
}