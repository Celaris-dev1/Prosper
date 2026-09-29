/**
 * Pure-logic wave spawner: computes spawn batches and timing without Phaser.
 */
import { scaleWave, WAVE_CONSTANTS } from './constants.js';
import type { WaveConfig } from './schema.js';
import { validateWaveConfig } from './schema.js';

export interface SpawnEntry {
  type: string;
  count: number;
  speed: number;
}

export interface SpawnBatch {
  wave: number;
  entries: SpawnEntry[];
  spawnIntervalMs: number;
}

export class WaveSpawner {
  private currentWave = 0;
  private remaining: SpawnEntry[] = [];
  private elapsedMs = 0;
  private intervalMs = WAVE_CONSTANTS.BASE_SPAWN_INTERVAL_MS;

  /**
   * Load a wave config; returns false if the config is invalid.
   */
  loadWave(config: WaveConfig): boolean {
    const result = validateWaveConfig(config);
    if (!result.valid) {
      return false;
    }
    const scaled = scaleWave(config.wave);
    this.currentWave = config.wave;
    this.intervalMs = config.spawnIntervalMs ?? scaled.spawnIntervalMs;
    this.elapsedMs = this.intervalMs;
    this.remaining = config.entries.map((entry) => ({
      type: entry.type,
      count: entry.count,
      speed: scaled.speed,
    }));
    return true;
  }

  get wave(): number {
    return this.currentWave;
  }

  get pendingCount(): number {
    return this.remaining.reduce((sum, e) => sum + e.count, 0);
  }

  get isComplete(): boolean {
    return this.remaining.length === 0;
  }

  /**
   * Advance time; returns the next enemy type to spawn, or null if none due.
   */
  tick(deltaMs: number): string | null {
    if (this.remaining.length === 0) {
      return null;
    }
    this.elapsedMs += deltaMs;
    if (this.elapsedMs < this.intervalMs) {
      return null;
    }
    this.elapsedMs -= this.intervalMs;
    const head = this.remaining[0];
    head.count -= 1;
    const type = head.type;
    if (head.count <= 0) {
      this.remaining.shift();
    }
    return type;
  }

  /**
   * Build a full spawn batch description for the loaded wave.
   */
  buildBatch(): SpawnBatch {
    const scaled = scaleWave(this.currentWave || 1);
    return {
      wave: this.currentWave,
      entries: this.remaining.map((e) => ({ ...e })),
      spawnIntervalMs: this.intervalMs,
      ...(scaled ? {} : {}),
    };
  }
}