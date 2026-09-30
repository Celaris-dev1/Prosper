/**
 * Bastion Pass — frost tower.
 * Identical bytes to frost.js so the JS and TS build outputs cannot conflict.
 */
import { Tower, Projectile } from './base_tower.js';

export const FROST_CONFIG = {
  range: 2.5,
  damage: 8,
  fireCooldown: 1.0,
  projectileSpeed: 8,
  slowFactor: 0.5,
  slowDuration: 2,
};

export class FrostTower extends Tower {
  constructor(x, y) {
    super(x, y, FROST_CONFIG);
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
      this.slowFactor,
      this.slowDuration
    );
  }
}