import { COMBAT, clampFinite } from './constants';

export interface DamageResult {
  /** Damage actually applied after armor mitigation. */
  applied: number;
  /** Remaining health after the hit. */
  remainingHealth: number;
  /** True when the target died from this hit. */
  killed: boolean;
}

/**
 * Pure damage math. Applies flat armor mitigation (floored at a minimum chip
 * damage so armored beetles are slow but never invulnerable).
 */
export function applyDamage(
  health: number,
  rawDamage: number,
  armor = 0,
): DamageResult {
  const hp = clampFinite(health, -9999, 999999, 0);
  const dmg = Math.max(0, clampFinite(rawDamage, 0, 9999, 0));
  const arm = Math.max(0, clampFinite(armor, 0, 9999, 0));
  // Armor reduces damage but never below 1 chip damage.
  const applied = Math.max(1, dmg - arm) * (dmg > 0 ? 1 : 0);
  const remaining = Math.max(0, hp - applied);
  return {
    applied,
    remainingHealth: remaining,
    killed: remaining <= 0 && hp > 0,
  };
}

/** Player-facing damage with shield absorption handled by caller. */
export function playerDamage(rawDamage: number): number {
  return Math.max(0, clampFinite(rawDamage, 0, 9999, 0));
}

/** Default armor lookup by enemy kind. */
export function armorForKind(kind: string | undefined): number {
  if (!kind) return 0;
  switch (kind) {
    case 'beetle':
    case 'enemy_heavy':
      return COMBAT.BEETLE_ARMOR;
    default:
      return 0;
  }
}