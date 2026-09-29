/**
 * Deterministic Monte Carlo combat simulator.
 * Simulates tick-based combat between the player and enemy squadrons
 * under different player strategies, producing RunResult data.
 */
import {
  Rng,
  DEFAULT_STRATEGIES,
  type RunResult,
  type SimulationConfig,
  type StrategyId,
  type StrategyProfile,
} from './models';

interface SimEnemy {
  kind: string;
  health: number;
  maxHealth: number;
  damage: number;
  fireInterval: number;
  speed: number;
  score: number;
  x: number;
  y: number;
  nextFireTick: number;
  alive: boolean;
}

export class CombatSimulator {
  readonly config: SimulationConfig;

  constructor(config: SimulationConfig) {
    this.config = config;
  }

  /** Run the full Monte Carlo sweep across all strategies. */
  runAll(): RunResult[] {
    const results: RunResult[] = [];
    const strategies = this.resolveStrategies();
    for (const id of Object.keys(strategies) as StrategyId[]) {
      for (let i = 0; i < this.config.runs; i++) {
        results.push(this.runOnce(id, strategies[id], i));
      }
    }
    return results;
  }

  /** Simulate a single combat run under one strategy. */
  runOnce(strategy: StrategyId, profile: StrategyProfile, runIndex: number): RunResult {
    const rng = new Rng((this.config.seed ?? 1337) + runIndex * 7919 + strategy.length * 104729);
    const cfg = this.config;
    let playerHealth = cfg.player.health;
    let score = 0;
    let enemiesKilled = 0;
    const ttkByKind: Record<string, number[]> = {};

    const enemies: SimEnemy[] = [];
    for (const [kind, stats] of Object.entries(cfg.enemies)) {
      for (let i = 0; i < stats.count; i++) {
        enemies.push({
          kind,
          health: stats.health,
          maxHealth: stats.health,
          damage: stats.damage,
          fireInterval: Math.max(1, Math.round(stats.fireIntervalMs / 16)),
          speed: stats.speed,
          score: stats.score,
          x: rng.range(40, 600),
          y: rng.range(60, 300),
          nextFireTick: rng.int(1, Math.max(2, stats.fireInterval)),
          alive: true,
        });
        ttkByKind[kind] = [];
      }
    }

    const fireIntervalTicks = Math.max(1, Math.round(cfg.player.fireIntervalMs / 16));
    let nextPlayerShot = 0;
    let playerX = 320;
    let playerDodgeCooldown = 0;
    let tick = 0;
    let playerDied = false;

    while (tick < cfg.maxTicks && playerHealth > 0 && enemies.some((e) => e.alive)) {
      // Player movement: dodge according to strategy uptime.
      if (playerDodgeCooldown > 0) playerDodgeCooldown--;
      const dodging = rng.next() < profile.dodgeUptime && playerDodgeCooldown === 0;
      if (dodging) {
        playerX = Math.max(20, Math.min(620, playerX + rng.range(-1, 1) * cfg.player.moveSpeed * 0.4));
        playerDodgeCooldown = 6;
      }

      // Player firing.
      if (tick >= nextPlayerShot && rng.next() < profile.fireUptime) {
        nextPlayerShot = tick + fireIntervalTicks;
        const target = this.pickTarget(enemies, profile, rng);
        if (target) {
          // Hit chance: dodging enemies are harder to hit; slower ones easier.
          const hitChance = 0.9 - Math.min(0.4, target.speed / 500) + (dodging ? -0.1 : 0);
          if (rng.next() < Math.max(0.2, hitChance)) {
            const startTick = ttkByKind[target.kind].length === 0 ? tick : (target as any).firstHitTick ?? tick;
            if (!(target as any).firstHitTick) (target as any).firstHitTick = tick;
            target.health -= cfg.player.damage;
            if (target.health <= 0) {
              target.alive = false;
              enemiesKilled++;
              score += target.score;
              const ttk = tick - ((target as any).firstHitTick ?? startTick);
              ttkByKind[target.kind].push(Math.max(1, ttk));
            }
          }
        }
      }

      // Enemy behavior: move and fire.
      for (const e of enemies) {
        if (!e.alive) continue;
        e.y += e.speed * 0.01;
        if (e.y > 340) e.y = 60; // wrap like a wave
        if (tick >= e.nextFireTick) {
          e.nextFireTick = tick + e.fireInterval;
          // Hit chance against player: dodging reduces incoming fire.
          const dodgeFactor = dodging ? 0.35 : 1;
          const aimError = Math.abs(e.x - playerX) / 600;
          if (rng.next() < (0.35 - aimError * 0.25) * dodgeFactor) {
            playerHealth -= e.damage;
            if (playerHealth <= 0) {
              playerDied = true;
              break;
            }
          }
        }
      }
      if (playerDied) break;
      tick++;
    }

    return {
      strategy,
      ticksSurvived: tick,
      playerDied,
      enemiesKilled,
      score,
      ttkByKind,
    };
  }

  private pickTarget(enemies: SimEnemy[], profile: StrategyProfile, rng: Rng): SimEnemy | null {
    const alive = enemies.filter((e) => e.alive);
    if (alive.length === 0) return null;
    const weights = alive.map((e) => Math.max(0.01, profile.targetWeights[e.kind] ?? 1));
    const total = weights.reduce((a, b) => a + b, 0);
    let roll = rng.next() * total;
    for (let i = 0; i < alive.length; i++) {
      roll -= weights[i];
      if (roll <= 0) return alive[i];
    }
    return alive[alive.length - 1];
  }

  private resolveStrategies(): Record<StrategyId, StrategyProfile> {
    const merged: Record<StrategyId, StrategyProfile> = { ...DEFAULT_STRATEGIES };
    const overrides = this.config.strategies ?? {};
    for (const id of Object.keys(overrides) as StrategyId[]) {
      const o = overrides[id];
      if (o) merged[id] = { ...merged[id], ...o };
    }
    return merged;
  }
}