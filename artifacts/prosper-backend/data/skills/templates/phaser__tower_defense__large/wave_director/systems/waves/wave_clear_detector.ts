/**
 * Wave clear detection: a wave is complete only when the scheduler has
 * emitted every spawn AND every spawned enemy has left the field
 * (killed or leaked). Handles the pending-enemy-cleanup edge case at
 * wave start by tracking per-wave counters.
 */

export interface WaveClearCallbacks {
  onWaveCleared?: (waveIndex: number) => void;
}

export class WaveClearDetector {
  private readonly callbacks: WaveClearCallbacks;
  private waveIndex = 0;
  private spawned = 0;
  private resolved = 0;
  private allSpawnedFlag = false;
  private clearedFired = false;
  private active = false;

  constructor(callbacks: WaveClearCallbacks = {}) {
    this.callbacks = callbacks;
  }

  get pendingEnemies(): number {
    return Math.max(0, this.spawned - this.resolved);
  }

  get isCleared(): boolean {
    return this.active && this.allSpawnedFlag && this.resolved >= this.spawned;
  }

  /** Begin tracking a new wave. Any stragglers from the previous wave are
   *  tolerated: they still count against `resolved` only if registered. */
  beginWave(waveIndex: number): void {
    this.waveIndex = Math.floor(waveIndex);
    this.spawned = 0;
    this.resolved = 0;
    this.allSpawnedFlag = false;
    this.clearedFired = false;
    this.active = true;
  }

  registerSpawn(): void {
    if (!this.active) return;
    this.spawned += 1;
  }

  registerRemoval(): void {
    if (!this.active) return;
    this.resolved += 1;
  }

  markAllSpawned(): void {
    this.allSpawnedFlag = true;
  }

  /** Tick: fires the cleared callback exactly once when conditions hold. */
  update(): boolean {
    if (this.clearedFired || !this.isCleared) return false;
    this.clearedFired = true;
    this.active = false;
    if (this.callbacks.onWaveCleared) {
      this.callbacks.onWaveCleared(this.waveIndex);
    }
    return true;
  }

  /** Force-clear (e.g. defeat or reset) without firing the callback. */
  abort(): void {
    this.active = false;
    this.clearedFired = true;
  }

  reset(): void {
    this.waveIndex = 0;
    this.spawned = 0;
    this.resolved = 0;
    this.allSpawnedFlag = false;
    this.clearedFired = false;
    this.active = false;
  }
}