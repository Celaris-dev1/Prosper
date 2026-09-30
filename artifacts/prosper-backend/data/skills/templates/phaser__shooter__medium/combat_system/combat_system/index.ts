/**
 * combat_system — public API surface.
 *
 * Re-exports the combat service and its support modules so integration_pass
 * can wire everything from a single entry point:
 *
 *   import { CombatSystem, COMBAT, ProjectilePool } from '.../combat_system';
 */
export { CombatSystem } from './CombatSystem';
export type { CombatSystemOptions } from './CombatSystem';
export { Projectile } from './Projectile';
export { COMBAT, clampFinite, isOutOfBounds } from './constants';
export type { CombatConstants } from './constants';
export { ProjectilePool } from './pool';
export type { ProjectilePoolOptions } from './pool';