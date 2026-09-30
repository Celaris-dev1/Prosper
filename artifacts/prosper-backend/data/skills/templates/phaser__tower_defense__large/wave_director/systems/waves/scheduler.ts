/**
 * scheduler.ts — turns a WaveDefinition into a flat, time-ordered spawn plan
 * and issues spawns against a clock.
 *
 * Pure timing logic, no Phaser dependency: the director feeds it `nowMs`
 * deltas each frame. This makes pause/resume trivial (just stop feeding time)
 * and keeps the whole thing unit-testable.
 */

import { WaveDefinition, WaveGroup } from './wave_state';

/** A single scheduled spawn event. */
export interface SpawnEvent {
  /** Absolute time (ms since wave start) at which to spawn. */
  atMs: number;
  /** Enemy kind key. */
  kind: string;
  /** 1-based ordinal within its group (for scaling/HP variety). */
  ordinal: number;
  /** True when this spawn is the boss. */
  isBoss: boolean;
}

/** Expand a wave definition into an ordered list of spawn events. */
export function buildSpawnPlan(def: WaveDefinition): SpawnEvent[] {
  const events: SpawnEvent[] = [];
  for (const g of def.groups) {
    for (let i = 0; i < g.count; i++) {
      events.push({
        atMs: g.delayMs + i * g.intervalMs,
        kind: g.kind,
        ordinal: i + 1,
        isBoss: def.isBoss && g.kind === 'enemy_boss',
      });
    }
  }
  events.sort((a, b) => a.atMs - b.atMs);
  return events;
}

/** Total number of enemies a wave will spawn. */
export function countWaveEnemies(def: WaveDefinition): number {
  return def.groups.reduce((sum, g: WaveGroup) => sum + g.count, 0);
}

/**
 * Drives a spawn plan against a clock. The director calls `tick(nowMs)` each
 * frame; due events are handed to the `spawn` callback exactly once.
 */
export class SpawnScheduler {
  private plan: SpawnEvent[] = [];
  private cursor = 0;
  private waveStartMs = 0;
  private started = false;
  /** Set true while a boss is unresolved — holds all remaining spawns. */
  private bossHold = false;

  constructor(
    /** Callback invoked to actually create an enemy. Return false to abort. */
    private spawn: (event: SpawnEvent) => boolean,
  ) {}

  /** Load a new plan and start counting time from `nowMs`. */
  start(def: WaveDefinition, nowMs: number): void {
    this.plan = buildSpawnPlan(def);
    this.cursor = 0;
    this.waveStartMs = nowMs;
    this.started = true;
    this.bossHold = false;
  }

  /** Lock spawning (boss wave: boss must resolve before escorts continue). */
  holdForBoss(): void {
    this.bossHold = true;
  }

  /** Boss resolved — release the hold. */
  releaseBossHold(): void {
    this.bossHold = false;
  }

  /** True when every event in the plan has been issued. */
  get isComplete(): boolean {
    return this.started && this.cursor >= this.plan.length;
  }

  /** Events remaining, including held ones. */
  get remaining(): number {
    return this.plan.length - this.cursor;
  }

  /**
   * Advance the scheduler. `nowMs` is the scene's clock (ms). Because pause
   * simply stops calling tick (or the director offsets the clock), pause/resume
   * mid-wave works without any special handling here.
   * @returns number of enemies spawned during this tick.
   */
  tick(nowMs: number): number {
    if (!this.started || this.bossHold) return 0;
    let spawned = 0;
    const elapsed = nowMs - this.waveStartMs;
    while (this.cursor < this.plan.length && this.plan[this.cursor].atMs <= elapsed) {
      const event = this.plan[this.cursor];
      this.cursor += 1;
      if (this.spawn(event)) {
        spawned += 1;
      }
    }
    return spawned;
  }

  /** Reset for a fresh wave. */
  reset(): void {
    this.plan = [];
    this.cursor = 0;
    this.started = false;
    this.bossHold = false;
  }
}