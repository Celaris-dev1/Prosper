import { Vector3 } from 'three';

export interface ProjectileConfig {
  position: Vector3;
  velocity: Vector3;
  damage: number;
  ownerId: string;
  radius: number;
  color: number;
}

export class Projectile {
  position: Vector3;
  velocity: Vector3;
  damage: number;
  ownerId: string;
  radius: number;
  color: number;
  alive: boolean;

  constructor(config: ProjectileConfig) {
    this.position = config.position;
    this.velocity = config.velocity;
    this.damage = config.damage;
    this.ownerId = config.ownerId;
    this.radius = config.radius;
    this.color = config.color;
    this.alive = true;
  }

  update(delta: number): void {
    this.position.add(this.velocity.clone().multiplyScalar(delta));
  }

  checkCollision(targetPosition: Vector3, targetRadius: number): boolean {
    if (!this.alive) return false;
    const distance = this.position.distanceTo(targetPosition);
    return distance <= this.radius + targetRadius;
  }

  destroy(): void {
    this.alive = false;
  }
}