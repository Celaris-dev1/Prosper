/**
 * Public surface of the projectile & effects system.
 * Re-exports the projectile base, ballistics helpers, hit resolution,
 * and splash damage logic for integration_pass to wire in.
 */

export * from './Projectile';
export * from './ballistics';
export * from './hit_resolution';
export * from './splash';

export const PROJECTILE_SYSTEM_VERSION = '1.0.0';