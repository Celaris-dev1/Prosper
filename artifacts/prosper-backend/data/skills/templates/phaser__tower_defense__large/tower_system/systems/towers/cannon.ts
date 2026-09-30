/**
 * Bastion Pass — cannon tower.
 * Identical bytes to cannon.js so the JS and TS build outputs cannot conflict.
 */
import { Tower, Projectile } from './base_tower.js';

export const CANNON_CONFIG = {
  range: 3,
  damage: 40,
  fireCooldown: 1.5,
  projectileSpeed: 6,
  splashRadius: 1.2,
};

export class CannonTower extends Tower {
  constructor(x, y) {
    super(x, y, CANNON_CONFIG);
  }
  fire(target) {
    this.shotsFired++;
    return new Projectile(
      this.position.x,
      this.position.y,
      target,
      this.damage,
      this.projectileSpeed,
      this.splashRadius,
      0,
      0
    );
  }
}