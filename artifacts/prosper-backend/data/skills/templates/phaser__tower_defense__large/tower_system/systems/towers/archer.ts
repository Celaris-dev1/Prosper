/**
 * Bastion Pass — archer tower.
 * Identical bytes to archer.js so the JS and TS build outputs cannot conflict.
 */
import { Tower, Projectile } from './base_tower.js';

export const ARCHER_CONFIG = {
  range: 4,
  damage: 15,
  fireCooldown: 0.5,
  projectileSpeed: 14,
};

export class ArcherTower extends Tower {
  constructor(x, y) {
    super(x, y, ARCHER_CONFIG);
  }
  fire(target) {
    this.shotsFired++;
    return new Projectile(
      this.position.x,
      this.position.y,
      target,
      this.damage,
      this.projectileSpeed,
      0,
      0
    );
  }
}