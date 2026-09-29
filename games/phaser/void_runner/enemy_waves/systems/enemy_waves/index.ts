/**
 * EnemyWavesSystem: orchestrates wave progression using WaveSpawner.
 */
import { WaveSpawner } from './wave_spawner.js';
import { scaleWave, WAVE_CONSTANTS } from './constants.js';
import { validateWaveTable } from './schema.js';
import type { WaveConfig } from './schema.js';

export interface WaveProgress {
  wave: number;
  pending: number;
  complete: boolean;
}

export class EnemyWavesSystem {
  private spawner = new WaveSpawner();
  private table: WaveConfig[] = [];
  private tableIndex = 0;

  /**
   * Install a wave table; returns false if the table is invalid.
   */
  loadTable(table: unknown): boolean {
    const result = validateWaveTable(table);
    if (!result.valid) {
      return false;
    }
    this.table = table as WaveConfig[];
    this.tableIndex = 0;
    return true;
  }

  /**
   * Start the next wave from the table. Returns true if a wave was started.
   */
  startNextWave(): boolean {
    if (this.tableIndex >= this.table.length) {
      return false;
    }
    const ok = this.spawner.loadWave(this.table[this.tableIndex]);
    if (ok) {
      this.tableIndex++;
    }
    return ok;
  }

  /**
   * Advance the current wave by deltaMs; returns spawned enemy types.
   */
  update(deltaMs: number): string[] {
    const spawned: string[] = [];
    let guard = 0;
    while (guard++ < 1000) {
      const type = this.spawner.tick(deltaMs);
      if (type === null) {
        break;
      }
      spawned.push(type);
    }
    return spawned;
  }

  get progress(): WaveProgress {
    return {
      wave: this.spawner.wave,
      pending: this.spawner.pendingCount,
      complete: this.spawner.isComplete,
    };
  }

  get maxWaves(): number {
    return WAVE_CONSTANTS.MAX_WAVE_COUNT;
  }

  /**
   * Difficulty preview for a wave number.
   */
  preview(wave: number) {
    return scaleWave(wave);
  }
}

export { WaveSpawner } from './wave_spawner.js';
export { WAVE_CONSTANTS, scaleWave } from './constants.js';
export { validateWaveConfig, validateWaveTable } from './schema.js';