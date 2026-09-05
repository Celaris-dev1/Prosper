import { Combatant, CombatResult, SimulationConfig, SimulationOutcome, CombatStats } from './types';

export class CombatSimulator {
  private rng: () => number;

  constructor(seed?: number) {
    this.rng = this.createRng(seed);
  }

  simulate(combatants: Combatant[], config: SimulationConfig): SimulationOutcome {
    const results: CombatResult[] = [];
    for (let i = 0; i < config.iterations; i++) {
      results.push(this.simulateSingle(combatants, config));
    }
    return this.aggregateResults(results, combatants, config);
  }

  private simulateSingle(combatants: Combatant[], config: SimulationConfig): CombatResult {
    // deep copy stats to avoid mutation
    const state = combatants.map(c => ({
      id: c.id,
      name: c.name,
      stats: { ...c.stats },
      hp: c.stats.health,
      alive: true,
    }));

    const damageDealt: Record<string, number> = {};
    const damageTaken: Record<string, number> = {};
    combatants.forEach(c => {
      damageDealt[c.id] = 0;
      damageTaken[c.id] = 0;
    });

    let tick = 0;
    while (tick < config.maxTicks) {
      // sort by speed descending
      const order = state.filter(s => s.alive).sort((a, b) => b.stats.speed - a.stats.speed);
      if (order.length <= 1) break; // only one alive or none
      for (const attacker of order) {
        if (!attacker.alive) continue;
        // choose a random alive target (not self)
        const targets = state.filter(s => s.alive && s.id !== attacker.id);
        if (targets.length === 0) break;
        const target = targets[Math.floor(this.rng() * targets.length)];
        const damage = this.calculateDamage(attacker.stats, target.stats);
        target.hp -= damage;
        damageDealt[attacker.id] += damage;
        damageTaken[target.id] += damage;
        if (target.hp <= 0) {
          target.alive = false;
          target.hp = 0;
        }
      }
      tick++;
      // check if only one alive
      const alive = state.filter(s => s.alive);
      if (alive.length <= 1) break;
    }

    const alive = state.filter(s => s.alive);
    const winnerId = alive.length === 1 ? alive[0].id : null;
    const hpRemaining: Record<string, number> = {};
    state.forEach(s => { hpRemaining[s.id] = s.hp; });

    return {
      winnerId,
      ticks: tick,
      damageDealt,
      damageTaken,
      hpRemaining,
    };
  }

  private calculateDamage(attacker: CombatStats, defender: CombatStats): number {
    const base = attacker.attack * (0.9 + this.rng() * 0.2); // 0.9-1.1
    const crit = this.rng() < attacker.critChance;
    const multiplier = crit ? attacker.critMultiplier : 1;
    const raw = base * multiplier;
    const reduction = defender.defense * 0.05; // simple mitigation
    const damage = Math.max(1, Math.floor(raw - reduction));
    return damage;
  }

  private aggregateResults(results: CombatResult[], combatants: Combatant[], config: SimulationConfig): SimulationOutcome {
    const winCount: Record<string, number> = {};
    combatants.forEach(c => { winCount[c.id] = 0; });
    let totalTicks = 0;
    const tickList: number[] = [];
    results.forEach(r => {
      if (r.winnerId) winCount[r.winnerId]++;
      totalTicks += r.ticks;
      tickList.push(r.ticks);
    });
    const winRate: Record<string, number> = {};
    combatants.forEach(c => {
      winRate[c.id] = winCount[c.id] / results.length;
    });
    const averageTicks = totalTicks / results.length;
    const sortedTicks = [...tickList].sort((a,b) => a-b);
    const ttkPercentiles: Record<number, number> = {};
    [50, 75, 95].forEach(p => {
      const idx = Math.floor((p/100) * sortedTicks.length);
      ttkPercentiles[p] = sortedTicks[idx];
    });
    return {
      config,
      results,
      winRate,
      averageTicks,
      ttkPercentiles,
    };
  }

  private createRng(seed?: number): () => number {
    if (seed === undefined) return Math.random;
    // simple LCG
    let s = seed;
    return () => {
      s = (s * 1664525 + 1013904223) % 4294967296;
      return s / 4294967296;
    };
  }
}