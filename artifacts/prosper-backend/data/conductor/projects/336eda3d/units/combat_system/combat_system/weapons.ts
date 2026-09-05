import { Projectile } from './projectiles';
import { Vector3 } from 'three';

export enum WeaponType {
  Cannon = 'cannon',
  Laser = 'laser',
  Missile = 'missile',
}

export interface WeaponConfig {
  name: string;
  type: WeaponType;
  damage: number;
  fireRate: number; // shots per second
  projectileSpeed: number;
  projectileColor: number;
  projectileRadius: number;
}

export class Weapon {
  readonly config: WeaponConfig;
  private cooldown: number;

  constructor(config: WeaponConfig) {
    this.config = config;
    this.cooldown = 0;
  }

  update(delta: number): void {
    if (this.cooldown > 0) {
      this.cooldown -= delta;
    }
  }

  canFire(): boolean {
    return this.cooldown <= 0;
  }

  fire(origin: Vector3, direction: Vector3, ownerId: string): Projectile | null {
    if (!this.canFire()) return null;
    this.cooldown = 1 / this.config.fireRate;
    const velocity = direction.clone().multiplyScalar(this.config.projectileSpeed);
    return new Projectile({
      position: origin.clone(),
      velocity,
      damage: this.config.damage,
      ownerId,
      radius: this.config.projectileRadius,
      color: this.config.projectileColor,
    });
  }
}