import Phaser from 'phaser';

/** Design constants for the player hover tank. Integration code reads these only. */
export const PLAYER_CONSTANTS = {
  // Chassis movement
  ACCELERATION: 900,
  DRAG: 0.86,
  MAX_SPEED: 340,
  BRAKE_DRAG: 0.72,

  // Hover wobble (visual only)
  WOBBLE_AMPLITUDE: 2.5,
  WOBBLE_FREQUENCY_HZ: 2.2,

  // Chassis rotation smoothing (radians lerp factor per frame @60fps)
  CHASSIS_ROTATION_LERP: 0.18,

  // Turret
  TURRET_ROTATION_LERP: 0.35,
  TURRET_OFFSET_Y: -6,

  // Health / damage
  MAX_HEALTH: 100,
  INVULNERABILITY_MS: 1200,
  KNOCKBACK_FORCE: 220,
  KNOCKBACK_DECAY: 0.90,
  LOW_HEALTH_THRESHOLD: 30,
  DAMAGE_FLASH_MS: 120,

  // Textures (keys loaded by the asset_pipeline preloader)
  TEXTURE_BODY: 'player_ship',
  TEXTURE_DAMAGED: 'player_ship_damaged',
  TEXTURE_SHIELD: 'player_shield',
  TEXTURE_THRUSTER: 'thruster',

  // Scene keys (declared scene graph)
  SCENE_GAME_OVER: 'game_over',
} as const;

export type PlayerConstants = typeof PLAYER_CONSTANTS;

/** Clamp helper used across the player system. */
export function clampFinite(value: number, min: number, max: number, fallback = 0): number {
  if (!Number.isFinite(value)) return fallback;
  return Phaser.Math.Clamp(value, min, max);
}