import { SimulationConfig, SimulationResult, BalanceReport, Stats } from './types';

export class CombatSimulator {
  private rng: () => number;

  constructor(seed?: number) {
    this.rng = this.createRng(seed ?? Date.now());
  }

  private createRng(seed: number): () => number {
    let a = seed;
    return function() {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      let t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    }
  }

  private roll(probability: number): boolean {
    return this.rng() < probability;
  }

  private calculateDamage(attacker: Stats, defender: Stats): number {
    let base = attacker.attack - defender.defense * 0.5;
    if (base < 1) base = 1;
    if (this.roll(attacker.critChance)) base *= 2;
    if (this.roll(attacker.missChance)) return 0;
    const variance = 0.8 + this.rng() * 0.4;
    return Math.floor(base * variance);
  }

  private simulateSingleCombat(config: SimulationConfig): { playerWon: boolean; turns: number; playerHealthRemaining: number; damageTaken: number } {
    let playerHealth = config.player.health;
    let enemyHealth = config.enemy.health;
    let turns = 0;
    let damageTaken = 0;

    const playerFirst = config.player.speed >= config.enemy.speed;

    while (playerHealth > 0 && enemyHealth > 0) {
      turns++;
      if (playerFirst) {
        const dmg = this.calculateDamage(config.player, config.enemy);
        enemyHealth -= dmg;
        if (enemyHealth <= 0) break;
        const enemyDmg = this.calculateDamage(config.enemy, config.player);
        playerHealth -= enemyDmg;
        damageTaken += enemyDmg;
      } else {
        const enemyDmg = this.calculateDamage(config.enemy, config.player);
        playerHealth -= enemyDmg;
        damageTaken += enemyDmg;
        if (playerHealth <= 0) break;
        const dmg = this.calculateDamage(config.player, config.enemy);
        enemyHealth -= dmg;
      }
    }

    return {
      playerWon: playerHealth > 0,
      turns,
      playerHealthRemaining: Math.max(0, playerHealth),
      damageTaken
    };
  }

  public runSimulation(config: SimulationConfig): SimulationResult {
    if (config.trials <= 0) throw new Error('trials must be positive');
    if (config.player.health <= 0 || config.enemy.health <= 0) throw new Error('health must be positive');
    if (config.player.attack < 0 || config.enemy.attack < 0) throw new Error('attack cannot be negative');
    if (config.player.defense < 0 || config.enemy.defense < 0) throw new Error('defense cannot be negative');
    if (config.player.speed < 0 || config.enemy.speed < 0) throw new Error('speed cannot be negative');
    if (config.player.critChance < 0 || config.player.critChance > 1) throw new Error('critChance must be between 0 and 1');
    if (config.player.missChance < 0 || config.player.missChance > 1) throw new Error('missChance must be between 0 and 1');
    if (config.enemy.critChance < 0 || config.enemy.critChance > 1) throw new Error('enemy critChance must be between 0 and 1');
    if (config.enemy.missChance < 0 || config.enemy.missChance > 1) throw new Error('enemy missChance must be between 0 and 1');

    let wins = 0;
    let totalTurns = 0;
    let totalHealthRemaining = 0;
    let totalDamageTaken = 0;

    for (let i = 0; i < config.trials; i++) {
      const result = this.simulateSingleCombat(config);
      if (result.playerWon) wins++;
      totalTurns += result.turns;
      totalHealthRemaining += result.playerHealthRemaining;
      totalDamageTaken += result.damageTaken;
    }

    return {
      winRate: wins / config.trials,
      averageTtk: totalTurns / config.trials,
      averagePlayerHealthRemaining: totalHealthRemaining / config.trials,
      averageDamageTaken: totalDamageTaken / config.trials
    };
  }

  public runBalanceReport(configs: SimulationConfig[]): BalanceReport {
    const results = configs.map(c => this.runSimulation(c));
    return { results };
  }
}