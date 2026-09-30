/**
 * Boss trigger: detects the final boss wave, spawns the boss once, and
 * locks all further spawning until the boss resolves (killed or leaked).
 */
import type { ScheduledSpawn } from './spawn_scheduler';

export interface BossTriggerCallbacks {
  onBossSpawnRequest: (boss: ScheduledSpawn) => void;
  onBossResolved: (outcome: 'killed' | 'leaked') => void;
  onLock?: () => void;
  onUnlock?: () => void;
}

export class BossTrigger {
  private readonly bossWaveIndex: number;
  private readonly bossSpec: ScheduledSpawn;
  private readonly callbacks: BossTriggerCallbacks;
  private bossSpawned = false;
  private bossResolved = false;
  private locked = false;

  constructor(
    bossWaveIndex: number,
    bossSpec: ScheduledSpawn,
    callbacks: BossTriggerCallbacks,
  ) {
    if (!Number.isFinite(bossWaveIndex) || bossWaveIndex < 1) {
      throw new Error(`BossTrigger: bossWaveIndex must be >= 1, got ${bossWaveIndex}`);
    }
    this.bossWaveIndex = Math.floor(bossWaveIndex);
    this.bossSpec = bossSpec;
    this.callbacks = callbacks;
  }

  get isBossWaveIndex(): number {
    return this.bossWaveIndex;
  }

  get isBossActive(): boolean {
    return this.bossSpawned && !this.bossResolved;
  }

  get isLocked(): boolean {
    return this.locked;
  }

  isBossWave(waveIndex: number): boolean {
    return Math.floor(waveIndex) === this.bossWaveIndex;
  }

  /**
   * Called when a wave starts. If this is the boss wave, spawn the boss
   * immediately and lock further spawning until it resolves.
   */
  onWaveStart(waveIndex: number): boolean {
    if (!this.isBossWave(waveIndex)) return false;
    if (this.bossSpawned && !this.bossResolved) return true; // already active
    this.bossSpawned = true;
    this.bossResolved = false;
    this.locked = true;
    if (this.callbacks.onLock) this.callbacks.onLock();
    this.callbacks.onBossSpawnRequest(this.bossSpec);
    return true;
  }

  /** Report the boss was killed. Unlocks spawning and notifies listeners. */
  resolveBoss(outcome: 'killed' | 'leaked'): void {
    if (!this.bossSpawned || this.bossResolved) return;
    this.bossResolved = true;
    if (this.locked) {
      this.locked = false;
      if (this.callbacks.onUnlock) this.callbacks.onUnlock();
    }
    this.callbacks.onBossResolved(outcome);
  }

  reset(): void {
    this.bossSpawned = false;
    this.bossResolved = false;
    this.locked = false;
  }
}