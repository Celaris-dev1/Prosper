/**
 * Projectile entity: handles movement, lifetime, and collision detection.
 */

import { Mesh, SphereGeometry, MeshBasicMaterial, Vector3, Object3D } from 'three';
import { WeaponConfig, Target, DamageType } from './types';
import { applyDamage } from './damage';

export class Projectile {
  readonly config: WeaponConfig;
  readonly mesh: Mesh;
  readonly velocity: Vector3;
  readonly damageType: DamageType;
  private age: number;
  private alive: boolean;

  constructor(config: WeaponConfig, origin: Vector3, direction: Vector3) {
    this.config = config;
    this.age = 0;
    this.alive = true;

    // Create visual mesh
    const geometry = new SphereGeometry(config.projectileRadius, 8, 8);
    const material = new MeshBasicMaterial({ color: config.color });
    this.mesh = new Mesh(geometry, material);
    this.mesh.position.copy(origin);

    // Set velocity
    this.velocity = direction.clone().multiplyScalar(config.projectileSpeed);

    // Map weapon type to damage type
    switch (config.type) {
      case 'laser':
        this.damageType = DamageType.Energy;
        break;
      case 'missile':
        this.damageType = DamageType.Explosive;
        break;
      case 'plasma':
        this.damageType = DamageType.Energy;
        break;
      default:
        this.damageType = DamageType.Kinetic;
    }
  }

  /** Update position and lifetime */
  update(delta: number): void {
    if (!this.alive) return;
    this.age += delta;
    if (this.age > this.config.projectileLifetime) {
      this.alive = false;
      return;
    }
    this.mesh.position.addScaledVector(this.velocity, delta);
  }

  /** Check collision with a target using distance check */
  checkCollision(target: Target): boolean {
    if (!this.alive) return false;
    const dist = this.mesh.position.distanceTo(target.object.position);
    const targetRadius = this.getTargetRadius(target.object);
    return dist < (this.config.projectileRadius + targetRadius);
  }

  /** Apply damage to target and mark projectile as dead */
  hit(target: Target): void {
    if (!this.alive) return;
    this.alive = false;
    applyDamage(target.damageable, this.config.damage, this.damageType);
  }

  /** Whether projectile is still active */
  isAlive(): boolean {
    return this.alive;
  }

  /** Remove mesh from scene (caller handles scene removal) */
  dispose(): void {
    this.mesh.geometry.dispose();
    (this.mesh.material as MeshBasicMaterial).dispose();
  }

  /** Approximate target radius from bounding sphere */
  private getTargetRadius(obj: Object3D): number {
    // If the object has a bounding sphere, use it; otherwise fallback to 1
    if (obj.userData.boundingRadius) {
      return obj.userData.boundingRadius as number;
    }
    // Simple heuristic: use scale magnitude
    return obj.scale.length() * 0.5;
  }
}