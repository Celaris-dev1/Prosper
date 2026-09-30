/** Slow effects stack multiplicatively but are capped so enemies never freeze. */
export const MAX_SLOW_FACTOR = 0.25; // enemies always keep >= 25% base speed

interface ActiveSlow {
  factor: number; // 0..1, 1 = no slow; e.g. 0.6 = 40% slow
  remainingMs: number;
}

export class StatusEffects {
  private slows: ActiveSlow[] = [];

  /** Apply (or refresh) a slow. factor is the speed multiplier (0 < factor <= 1). */
  applySlow(factor: number, durationMs: number): void {
    if (!Number.isFinite(factor) || !Number.isFinite(durationMs) || durationMs <= 0) return;
    const f = Math.min(1, Math.max(0.05, factor));
    this.slows.push({ factor: f, remainingMs: durationMs });
  }

  /** Combined multiplier of all active slows, floored at MAX_SLOW_FACTOR. */
  speedMultiplier(): number {
    if (this.slows.length === 0) return 1;
    let combined = 1;
    for (const s of this.slows) combined *= s.factor;
    return Math.max(MAX_SLOW_FACTOR, combined);
  }

  get isSlowed(): boolean {
    return this.slows.length > 0;
  }

  update(deltaMs: number): void {
    if (this.slows.length === 0) return;
    const dt = Math.max(0, deltaMs);
    this.slows = this.slows.filter((s) => {
      s.remainingMs -= dt;
      return s.remainingMs > 0;
    });
  }

  clear(): void {
    this.slows.length = 0;
  }
}