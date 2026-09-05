/**
 * Monte Carlo combat simulation engine.
 * Simulates simplified real-time combat between two combatants.
 * Uses a seeded RNG for deterministic runs.
 */

export interface CombatStats {
  health: number;
  attack: number;
  defense: number;
  speed: number; // attacks per second
  critChance: number; // 0..1
  critMultiplier: number; // >1
  dodgeChance: number; // 0..1
}

export interface CombatantConfig {
  name: string;
  stats: CombatStats;
}

export interface SimulationConfig {
  attacker: CombatantConfig;
  defender: CombatantConfig;
  iterations: number;
  seed?: number;
  maxTime?: number; // seconds, default 60
}

export interface SimulationResult {
  attackerWins: boolean;
  timeToKill: number; // seconds
  damageDealt: number;
  damageTaken: number;
}

export class CombatSimulator {
  private rng: () => number;

  constructor(seed?: number) {
    this.rng = seed !== undefined ? this.mulberry32(seed) : Math.random;
  }

  /**
   * Run the simulation `iterations` times.
   */
  simulate(config: SimulationConfig): SimulationResult[] {
    this.validateConfig(config);
    const results: SimulationResult[] = [];
    for (let i = 0; i < config.iterations; i++) {
      results.push(this.simulateOne(config));
    }
    return results;
  }

  private simulateOne(config: SimulationConfig): SimulationResult {
    const dt = 0.1; // 100ms tick
    const maxTime = config.maxTime ?? 60;
    let time = 0;
    let attackerHealth = config.attacker.stats.health;
    let defenderHealth = config.defender.stats.health;
    let attackerDamageDealt = 0;
    let attackerDamageTaken = 0;

    const attackerInterval = 1 / config.attacker.stats.speed;
    const defenderInterval = 1 / config.defender.stats.speed;
    let attackerNextAttack = attackerInterval;
    let defenderNextAttack = defenderInterval;

    while (time < maxTime && attackerHealth > 0 && defenderHealth > 0) {
      time += dt;

      if (time >= attackerNextAttack) {
        const dmg = this.calculateDamage(config.attacker.stats, config.defender.stats);
        defenderHealth -= dmg;
        attackerDamageDealt += dmg;
        attackerNextAttack += attackerInterval;
      }

      if (time >= defenderNextAttack) {
        const dmg = this.calculateDamage(config.defender.stats, config.attacker.stats);
        attackerHealth -= dmg;
        attackerDamageTaken += dmg;
        defenderNextAttack += defenderInterval;
      }
    }

    return {
      attackerWins: defenderHealth <= 0,
      timeToKill: time,
      damageDealt: attackerDamageDealt,
      damageTaken: attackerDamageTaken,
    };
  }

  private calculateDamage(attacker: CombatStats, defender: CombatStats): number {
    // Damage formula: attack * (1 - defense/(defense+100)) * crit multiplier
    let damage = attacker.attack * (1 - defender.defense / (defender.defense + 100));
    if (this.rng() < attacker.critChance) {
      damage *= attacker.critMultiplier;
    }
    if (this.rng() < defender.dodgeChance) {
      damage = 0;
    }
    return Math.max(0, damage);
  }

  private validateConfig(config: SimulationConfig): void {
    if (config.iterations <= 0) throw new Error('iterations must be positive');
    if (config.attacker.stats.health <= 0 || config.defender.stats.health <= 0) {
      throw new Error('health must be positive');
    }
    if (config.attacker.stats.speed <= 0 || config.defender.stats.speed <= 0) {
      throw new Error('speed must be positive');
    }
    if (config.attacker.stats.critChance < 0 || config.attacker.stats.critChance > 1 ||
        config.defender.stats.critChance < 0 || config.defender.stats.critChance > 1) {
      throw new Error('critChance must be between 0 and 1');
    }
    if (config.attacker.stats.dodgeChance < 0 || config.attacker.stats.dodgeChance > 1 ||
        config.defender.stats.dodgeChance < 0 || config.defender.stats.dodgeChance > 1) {
      throw new Error('dodgeChance must be between 0 and 1');
    }
  }

  private mulberry32(a: number): () => number {
    return function() {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
}