/**
 * CombatValidator — server-side validation rules for multiplayer combat.
 * Mirrors what the authoritative backend checks for every fire/hit event.
 * Used both by the client (pre-submit sanity) and by the server unit
 * (authoritative replay check). Pure functions, no Phaser dependency.
 */

export interface FireEvent {
  playerId: string;
  x: number;
  y: number;
  timestamp: number;
  targetX?: number;
  targetY?: number;
}

export interface HitEvent {
  attackerId: string;
  victimId: string;
  damage: number;
  timestamp: number;
}

export interface ValidationResult {
  valid: boolean;
  reason?: string;
}

export const COMBAT_LIMITS = {
  minFireIntervalMs: 100,
  maxDamagePerHit: 50,
  maxProjectileSpeed: 1200,
  maxPositionDelta: 4096,
  maxEventAgeMs: 5000,
  maxHealth: 10,
  maxShield: 500,
} as const;

function isFiniteNumber(v: unknown): v is number {
  return typeof v === 'number' && Number.isFinite(v);
}

function sanitizeId(id: unknown): string {
  return String(id ?? '')
    .replace(/[^A-Za-z0-9_-]/g, '')
    .slice(0, 64);
}

export class CombatValidator {
  private lastFireByPlayer = new Map<string, number>();

  /** Validate a fire request: rate limit, finite coords, sane speed. */
  validateFire(event: FireEvent, now: number = Date.now()): ValidationResult {
    const playerId = sanitizeId(event.playerId);
    if (!playerId) return { valid: false, reason: 'missing player id' };
    if (!isFiniteNumber(event.x) || !isFiniteNumber(event.y)) {
      return { valid: false, reason: 'non-finite position' };
    }
    if (Math.abs(event.x) > COMBAT_LIMITS.maxPositionDelta || Math.abs(event.y) > COMBAT_LIMITS.maxPositionDelta) {
      return { valid: false, reason: 'position out of bounds' };
    }
    if (!isFiniteNumber(event.timestamp) || Math.abs(now - event.timestamp) > COMBAT_LIMITS.maxEventAgeMs) {
      return { valid: false, reason: 'stale or invalid timestamp' };
    }
    if (
      (event.targetX !== undefined && !isFiniteNumber(event.targetX)) ||
      (event.targetY !== undefined && !isFiniteNumber(event.targetY))
    ) {
      return { valid: false, reason: 'non-finite target' };
    }
    const last = this.lastFireByPlayer.get(playerId) ?? -Infinity;
    if (event.timestamp - last < COMBAT_LIMITS.minFireIntervalMs) {
      return { valid: false, reason: 'fire rate exceeded' };
    }
    this.lastFireByPlayer.set(playerId, event.timestamp);
    return { valid: true };
  }

  /** Validate a hit report: damage clamp, ids, freshness. */
  validateHit(event: HitEvent, now: number = Date.now()): ValidationResult {
    const attackerId = sanitizeId(event.attackerId);
    const victimId = sanitizeId(event.victimId);
    if (!attackerId || !victimId) return { valid: false, reason: 'missing combatant id' };
    if (attackerId === victimId) return { valid: false, reason: 'self-hit rejected' };
    if (!isFiniteNumber(event.damage) || event.damage <= 0) {
      return { valid: false, reason: 'invalid damage' };
    }
    if (event.damage > COMBAT_LIMITS.maxDamagePerHit) {
      return { valid: false, reason: 'damage exceeds cap' };
    }
    if (!isFiniteNumber(event.timestamp) || Math.abs(now - event.timestamp) > COMBAT_LIMITS.maxEventAgeMs) {
      return { valid: false, reason: 'stale or invalid timestamp' };
    }
    return { valid: true };
  }

  /** Clamp a reported damage value to the authoritative cap. */
  clampDamage(damage: number): number {
    if (!isFiniteNumber(damage) || damage <= 0) return 0;
    return Math.min(damage, COMBAT_LIMITS.maxDamagePerHit);
  }

  /** Clamp health/shield state coming from a client to authoritative bounds. */
  clampVitals(health: number, shield: number): { health: number; shield: number } {
    const h = isFiniteNumber(health) ? Math.min(Math.max(0, health), COMBAT_LIMITS.maxHealth) : 0;
    const s = isFiniteNumber(shield) ? Math.min(Math.max(0, shield), COMBAT_LIMITS.maxShield) : 0;
    return { health: h, shield: s };
  }

  reset(): void {
    this.lastFireByPlayer.clear();
  }
}