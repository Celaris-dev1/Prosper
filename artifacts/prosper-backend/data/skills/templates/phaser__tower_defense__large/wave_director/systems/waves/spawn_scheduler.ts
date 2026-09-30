/**
 * Spawn scheduler: converts a wave's composition into a timed spawn plan
 * and emits spawn events as the wave clock advances. Supports pause/resume
 * mid-wave and a hard lock (boss wave) that freezes all spawning until
 * the lock is released.
 */

export interface ScheduledSpawn {
  /** Absolute wave-clock time in ms at which this spawn fires. */
  atMs: number;
  /** Enemy kind key, e.g. 'enemy_green'. */
  kind: string;
  /** Optional per-spawn overrides forwarded to the enemy factory. */
  health?: number;
  speed?: number;
  isBoss?: boolean;
}

export interface SpawnGroupSpec {
  kind: string;
  count: number;
  /** Delay in ms from wave start before the first spawn of this group. */
  startDelayMs?: number;
  /** Gap in ms between spawns inside this group. */
  intervalMs?: number;
  health?: number;
  speed?: number;
  isBoss?: boolean;
}

export interface SpawnSchedulerCallbacks {
  onSpawn: (spawn: ScheduledSpawn) => void;
  onAllSpawned?: () => void;
}

export class SpawnScheduler {
  private queue: ScheduledSpawn[] = [];
  private cursor = 0;
  private clockMs = 0;
  private paused = false;
  private locked = false;
  private allSpawnedFired = false;
  private readonly callbacks: SpawnSchedulerCallbacks;

  constructor(groups: SpawnGroupSpec[], callbacks: SpawnSchedulerCallbacks) {
    this.callbacks = callbacks;
    this.queue = SpawnScheduler.buildPlan(groups);
  }

  /** Flatten group specs into one absolute-time, sorted spawn queue. */
  static buildPlan(groups: SpawnGroupSpec[]): ScheduledSpawn[] {
    const plan: ScheduledSpawn[] = [];
    for (const g of groups) {
      if (!g || typeof g.kind !== 'string' || g.kind.length === 0) continue;
      const count = Math.max(0, Math.floor(g.count));
      if (count === 0) continue;
      const delay = Math.max(0, g.startDelayMs ?? 0);
      const interval = Math.max(0, g.intervalMs ?? 500);
      for (let i = 0; i < count; i++) {
        plan.push({
          atMs: delay + i * interval,
          kind: g.kind,
          health: g.health,
          speed: g.speed,
          isBoss: !!g.isBoss,
        });
      }
    }
    plan.sort((a, b) => a.atMs - b.atMs);
    return plan;
  }

  get pendingCount(): number {
    return this.queue.length - this.cursor;
  }

  get allSpawned(): boolean {
    return this.cursor >= this.queue.length;
  }

  get isPaused(): boolean {
    return this.paused;
  }

  get isLocked(): boolean {
    return this.locked;
  }

  /**
   * Advance the wave clock. Emits every spawn whose time has come via
   * the onSpawn callback. Does nothing while paused or boss-locked.
   */
  update(deltaMs: number): void {
    if (this.paused || this.locked) return;
    if (!Number.isFinite(deltaMs) || deltaMs <= 0) return;
    this.clockMs += deltaMs;
    while (this.cursor < this.queue.length && this.queue[this.cursor].atMs <= this.clockMs) {
      const spawn = this.queue[this.cursor];
      this.cursor += 1;
      this.callbacks.onSpawn(spawn);
    }
    if (this.allSpawned && !this.allSpawnedFired) {
      this.allSpawnedFired = true;
      if (this.callbacks.onAllSpawned) {
        this.callbacks.onAllSpawned();
      }
    }
  }

  pause(): void {
    this.paused = true;
  }

  resume(): void {
    this.paused = false;
  }

  /** Boss wave: freeze spawning until the boss resolves. */
  lock(): void {
    this.locked = true;
  }

  unlock(): void {
    this.locked = false;
  }

  reset(groups?: SpawnGroupSpec[]): void {
    if (groups) this.queue = SpawnScheduler.buildPlan(groups);
    this.cursor = 0;
    this.clockMs = 0;
    this.paused = false;
    this.locked = false;
    this.allSpawnedFired = false;
  }
}