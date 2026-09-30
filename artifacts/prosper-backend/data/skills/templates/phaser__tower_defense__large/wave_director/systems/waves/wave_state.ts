/**
 * Wave state machine for Bastion Pass.
 * Tracks the current wave index, phase, pause state, and validates
 * wave-index bounds. Requesting a wave past the last triggers the
 * victory flow instead of crashing.
 *
 * Also owns the canonical wave table (WAVES), its derived constants
 * (TOTAL_WAVES, BOSS_WAVE_INDEX), and the wave definition types
 * (WaveDefinition, WaveGroup) so sibling modules can import them
 * from a single source of truth.
 */

export type WavePhase =
  | 'idle'
  | 'countdown'
  | 'active'
  | 'boss_lock'
  | 'victory'
  | 'defeat';

/** One homogeneous batch of enemies within a wave. */
export interface WaveGroup {
  /** Enemy kind key, e.g. 'enemy_grunt'. */
  kind: string;
  /** How many enemies in this group. */
  count: number;
  /** Delay (ms) from wave start before the first spawn of this group. */
  delayMs: number;
  /** Gap (ms) between consecutive spawns of this group. */
  intervalMs: number;
}

/** A full wave definition: an ordered list of spawn groups. */
export interface WaveDefinition {
  /** 1-based wave number. */
  index: number;
  /** Human-readable label for the HUD. */
  label: string;
  /** Spawn groups, expanded in order by the scheduler. */
  groups: WaveGroup[];
  /** True when this wave contains the boss (holds subsequent spawns). */
  isBoss: boolean;
}

/**
 * The canonical wave table. Index 0 is wave 1 (callers use 1-based
 * indices; subtract one before indexing).
 */
export const WAVES: WaveDefinition[] = [
  {
    index: 1,
    label: 'First Contact',
    isBoss: false,
    groups: [
      { kind: 'enemy_grunt', count: 6, delayMs: 0, intervalMs: 900 },
    ],
  },
  {
    index: 2,
    label: 'Skirmish',
    isBoss: false,
    groups: [
      { kind: 'enemy_grunt', count: 8, delayMs: 0, intervalMs: 750 },
      { kind: 'enemy_runner', count: 4, delayMs: 4000, intervalMs: 1200 },
    ],
  },
  {
    index: 3,
    label: 'Pressure',
    isBoss: false,
    groups: [
      { kind: 'enemy_grunt', count: 10, delayMs: 0, intervalMs: 650 },
      { kind: 'enemy_runner', count: 6, delayMs: 3000, intervalMs: 1000 },
      { kind: 'enemy_tank', count: 2, delayMs: 8000, intervalMs: 2500 },
    ],
  },
  {
    index: 4,
    label: 'The Gatekeeper',
    isBoss: true,
    groups: [
      { kind: 'enemy_grunt', count: 8, delayMs: 0, intervalMs: 700 },
      { kind: 'enemy_boss', count: 1, delayMs: 6000, intervalMs: 0 },
    ],
  },
  {
    index: 5,
    label: 'Onslaught',
    isBoss: false,
    groups: [
      { kind: 'enemy_runner', count: 10, delayMs: 0, intervalMs: 600 },
      { kind: 'enemy_tank', count: 4, delayMs: 5000, intervalMs: 2000 },
      { kind: 'enemy_grunt', count: 12, delayMs: 9000, intervalMs: 500 },
    ],
  },
  {
    index: 6,
    label: 'Bastion Breaker',
    isBoss: true,
    groups: [
      { kind: 'enemy_tank', count: 3, delayMs: 0, intervalMs: 2200 },
      { kind: 'enemy_runner', count: 8, delayMs: 4000, intervalMs: 800 },
      { kind: 'enemy_boss', count: 1, delayMs: 12000, intervalMs: 0 },
    ],
  },
];

/** Total number of waves in the campaign. */
export const TOTAL_WAVES: number = WAVES.length;

/** 1-based index of the first boss wave. */
export const BOSS_WAVE_INDEX: number = WAVES.findIndex((w) => w.isBoss) + 1;

export interface WaveRequestResult {
  ok: boolean;
  reason?: 'wave_in_progress' | 'out_of_range' | 'past_last_wave' | 'paused' | 'already_victory';
  wave?: number;
  victory?: boolean;
}

export interface WaveStateCallbacks {
  onPhaseChange?: (from: WavePhase, to: WavePhase) => void;
  onVictory?: () => void;
}

export class WaveState {
  private currentWave = 0;
  private phase: WavePhase = 'idle';
  private paused = false;
  private readonly totalWaves: number;
  private readonly callbacks: WaveStateCallbacks;

  constructor(totalWaves: number, callbacks: WaveStateCallbacks = {}) {
    if (!Number.isFinite(totalWaves) || totalWaves < 1) {
      throw new Error(`WaveState: totalWaves must be >= 1, got ${totalWaves}`);
    }
    this.totalWaves = Math.floor(totalWaves);
    this.callbacks = callbacks;
  }

  get wave(): number {
    return this.currentWave;
  }

  get totalWaveCount(): number {
    return this.totalWaves;
  }

  get currentPhase(): WavePhase {
    return this.phase;
  }

  get isPaused(): boolean {
    return this.paused;
  }

  get inProgress(): boolean {
    return this.phase === 'active' || this.phase === 'boss_lock' || this.phase === 'countdown';
  }

  get isLastWave(): boolean {
    return this.currentWave === this.totalWaves;
  }

  get isFinished(): boolean {
    return this.phase === 'victory' || this.phase === 'defeat';
  }

  setPhase(next: WavePhase): void {
    if (next === this.phase) return;
    const from = this.phase;
    this.phase = next;
    if (this.callbacks.onPhaseChange) {
      this.callbacks.onPhaseChange(from, next);
    }
  }

  /**
   * Validate + apply a request to begin a wave. Handles the early-call
   * button input validation edge case and the victory edge case.
   */
  requestWave(index: number): WaveRequestResult {
    if (this.phase === 'victory') {
      return { ok: false, reason: 'already_victory' };
    }
    if (this.paused) {
      return { ok: false, reason: 'paused', wave: this.currentWave };
    }
    if (this.inProgress) {
      return { ok: false, reason: 'wave_in_progress', wave: this.currentWave };
    }
    if (!Number.isInteger(index) || index < 1) {
      return { ok: false, reason: 'out_of_range' };
    }
    if (index > this.totalWaves) {
      // Requesting a wave past the last triggers victory instead of erroring.
      this.currentWave = this.totalWaves;
      this.setPhase('victory');
      if (this.callbacks.onVictory) {
        this.callbacks.onVictory();
      }
      return { ok: true, wave: this.totalWaves, victory: true };
    }
    this.currentWave = index;
    this.setPhase('countdown');
    return { ok: true, wave: index };
  }

  /** Begin the actual spawning phase of the current wave. */
  beginWave(): void {
    if (this.phase === 'countdown' || this.phase === 'idle') {
      this.setPhase('active');
    }
  }

  /** Enter boss-lock while the boss is unresolved. */
  lockOnBoss(): void {
    if (this.phase === 'active') {
      this.setPhase('boss_lock');
    }
  }

  /** Release boss-lock back to active (boss defeated, spawns resume). */
  releaseBossLock(): void {
    if (this.phase === 'boss_lock') {
      this.setPhase('active');
    }
  }

  /** Mark the current wave cleared; returns true if that was the last wave. */
  completeWave(): boolean {
    if (this.currentWave >= this.totalWaves) {
      this.setPhase('victory');
      if (this.callbacks.onVictory) {
        this.callbacks.onVictory();
      }
      return true;
    }
    this.setPhase('idle');
    return false;
  }

  /** Enter the defeat state. */
  defeat(): void {
    this.setPhase('defeat');
  }

  pause(): void {
    this.paused = true;
  }

  resume(): void {
    this.paused = false;
  }
}