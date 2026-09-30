export interface CombatTuning {
  walkerSpeed: number;
  flyerSpeed: number;
  stompBounceVelocity: number;
  knockbackX: number;
  knockbackY: number;
  invulnerabilityMs: number;
  stompTopTolerance: number;
  cleanupMargin: number;
}

export const DEFAULT_COMBAT_TUNING: Readonly<CombatTuning> = Object.freeze({
  walkerSpeed: 70,
  flyerSpeed: 95,
  stompBounceVelocity: 420,
  knockbackX: 260,
  knockbackY: 300,
  invulnerabilityMs: 1200,
  stompTopTolerance: 18,
  cleanupMargin: 256,
});

export function resolveCombatTuning(input: Partial<CombatTuning> = {}): CombatTuning {
  const tuning = { ...DEFAULT_COMBAT_TUNING, ...input };
  for (const [key, value] of Object.entries(tuning)) {
    if (!Number.isFinite(value) || value < 0) {
      throw new RangeError(`Invalid combat tuning value for ${key}`);
    }
  }
  if (tuning.stompBounceVelocity <= 0) {
    throw new RangeError('stompBounceVelocity must be positive magnitude');
  }
  if (tuning.walkerSpeed === 0 || tuning.flyerSpeed === 0) {
    throw new RangeError('Enemy speeds must be greater than zero');
  }
  return tuning;
}