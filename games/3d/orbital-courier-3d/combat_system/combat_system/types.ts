/**
 * Core type definitions for the combat system.
 * These types are shared across all combat modules.
 */

import { Object3D } from 'three';

/** Weapon categories */
export enum WeaponType {
  Laser = 'laser',
  Missile = 'missile',
  Plasma = 'plasma',
}

/** Damage categories for armor/hull interactions */
export enum DamageType {
  Kinetic = 'kinetic',   // physical impact (missiles, projectiles)
  Energy = 'energy',     // laser/plasma
  Explosive = 'explosive', // area effect
}

/** Configuration for a weapon instance */
export interface WeaponConfig {
  readonly id: string;
  readonly name: string;
  readonly type: WeaponType;
  /** Base damage per hit */
  readonly damage: number;
  /** Shots per second */
  readonly fireRate: number;
  /** Projectile speed (units/sec) */
  readonly projectileSpeed: number;
  /** Projectile lifetime (seconds) */
  readonly projectileLifetime: number;
  /** Collision radius of projectile */
  readonly projectileRadius: number;
  /** Visual color of projectile */
  readonly color: number;
  /** Optional spread in radians */
  readonly spread?: number;
}

/** Damageable entity (ship, asteroid, etc.) */
export interface Damageable {
  /** Current shield points */
  shield: number;
  /** Current hull points */
  hull: number;
  /** Current armor points */
  armor: number;
  /** Maximum values for regeneration/repair */
  readonly maxShield: number;
  readonly maxHull: number;
  readonly maxArmor: number;
}

/** Result of applying damage to a Damageable */
export interface HitResult {
  /** Total damage actually applied (after mitigation) */
  damageApplied: number;
  /** Damage absorbed by shield */
  shieldDamage: number;
  /** Damage applied to hull */
  hullDamage: number;
  /** Damage applied to armor */
  armorDamage: number;
  /** True if hull reached 0 */
  destroyed: boolean;
}

/** A target that can be hit by a projectile */
export interface Target {
  /** 3D object for position and collision */
  readonly object: Object3D;
  /** Damageable stats */
  readonly damageable: Damageable;
}