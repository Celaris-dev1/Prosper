/**
 * Health + armor model for enemies. Armor subtracts flat damage per hit but
 * never fully blocks a hit (minimum 1 damage), so armored ogres are slow to
 * kill but never invulnerable.
 */
export const MIN_DAMAGE_PER_HIT = 1;

export class EnemyHealth {
  private current: number;
  readonly max: number;
  readonly armor: number;

  constructor(max: number, armor: number) {
    this.max = Math.max(1, Math.round(max));
    this.armor = Math.max(0, armor);
    this.current = this.max;
  }

  get value(): number { return this.current; }
  get isAlive(): boolean { return this.current > 0; }
  get fraction(): number { return this.current / this.max; }

  /** Apply raw damage; armor reduces it. Returns health remaining. */
  applyDamage(amount: number): number {
    if (this.current <= 0) return 0;
    const raw = Number.isFinite(amount) ? amount : 0;
    if (raw <= 0) return this.current;
    const effective = Math.max(MIN_DAMAGE_PER_HIT, raw - this.armor);
    this.current = Math.max(0, this.current - effective);
    return this.current;
  }

  /** True damage ignores armor (e.g. boss-killer effects). */
  applyTrueDamage(amount: number): number {
    if (this.current <= 0) return 0;
    const raw = Number.isFinite(amount) ? Math.max(0, amount) : 0;
    this.current = Math.max(0, this.current - raw);
    return this.current;
  }

  heal(amount: number): number {
    if (this.current <= 0) return 0;
    this.current = Math.min(this.max, this.current + Math.max(0, amount));
    return this.current;
  }
}