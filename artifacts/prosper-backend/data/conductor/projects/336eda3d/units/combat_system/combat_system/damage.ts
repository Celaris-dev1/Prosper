export enum DamageType {
  Kinetic = 'kinetic',
  Energy = 'energy',
  Explosive = 'explosive',
}

export interface DamageModelConfig {
  maxShield: number;
  maxHull: number;
  armorRating: number; // 0..1, reduces damage after shield
}

export class DamageModel {
  shield: number;
  hull: number;
  maxShield: number;
  maxHull: number;
  armorRating: number;

  constructor(config: DamageModelConfig) {
    this.maxShield = config.maxShield;
    this.maxHull = config.maxHull;
    this.armorRating = config.armorRating;
    this.shield = config.maxShield;
    this.hull = config.maxHull;
  }

  applyDamage(amount: number, type: DamageType): void {
    if (amount <= 0) return;
    let remaining = amount;

    // Shield absorbs first
    if (this.shield > 0) {
      const absorbed = Math.min(this.shield, remaining);
      this.shield -= absorbed;
      remaining -= absorbed;
    }

    // Armor mitigates hull damage
    if (remaining > 0) {
      const mitigated = remaining * (1 - this.armorRating);
      this.hull -= mitigated;
    }

    // Clamp to zero
    if (this.shield < 0) this.shield = 0;
    if (this.hull < 0) this.hull = 0;
  }

  isDestroyed(): boolean {
    return this.hull <= 0;
  }

  getShieldPercent(): number {
    return this.maxShield > 0 ? this.shield / this.maxShield : 0;
  }

  getHullPercent(): number {
    return this.maxHull > 0 ? this.hull / this.maxHull : 0;
  }
}