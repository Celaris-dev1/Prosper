import { WAVE_EVENTS, EmitterLike, emitSafe } from './events';
import { IntermissionCountdown } from './countdown';

export type WavePhase = 'idle' | 'intermission' | 'active' | 'victory' | 'defeat';

export interface WaveEntry {
  /** Human label, e.g. "Wave 3". */
  label?: string;
  /** Spawn instructions handed to the spawner. Free-form per integrator. */
  spawns?: unknown;
  /** Optional per-wave intermission override in seconds. */
  intermissionSeconds?: number;
}

export interface WaveDirectorOptions {
  /** Ordered wave table. An empty/exhausted table means instant victory. */
  waves?: WaveEntry[];
  /** Seconds between waves. */
  intermissionSeconds?: number;
  /** Emitter (e.g. Phaser scene events) for wave signals. */
  emitter?: EmitterLike | null;
  /** Called to actually spawn a wave. Receives the wave entry. */
  spawnWave?: (entry: WaveEntry, waveIndex: number) => void;
  /** Returns the number of live enemies. Used for clear detection. */
  getLiveEnemyCount?: () => number;
  /** Called to purge stuck enemies (auto-kill after the safety timer). */
  purgeEnemies?: (reason: string) => void;
  /** Returns true while the player is dead. */
  isPlayerDead?: () => boolean;
  /** Safety timer before auto-killing unreachable enemies. */
  stuckEnemyTimeoutMs?: number;
}

const DEFAULT_INTERMISSION_SECONDS = 4;
const DEFAULT_STUCK_TIMEOUT_MS = 90_000;

/**
 * Orchestrates wave progression: intermission countdowns, wave banners,
 * spawn triggering, clear detection, victory and defeat triggers.
 *
 * Error handling / edge cases (per unit spec):
 *  - Exhausted wave table -> victory (fails safe).
 *  - Double wave-starts are guarded (startWave is idempotent per phase).
 *  - Player death on the same frame the last enemy dies -> DEFEAT wins.
 *  - Enemies stuck unreachable -> auto-kill after 90s, then clear.
 *  - Pause-safe: the integrator stops calling update() while paused; all
 *    timers are delta-driven so they resume exactly where they left off.
 */
export class WaveDirector {
  readonly waves: WaveEntry[];
  readonly countdown: IntermissionCountdown;
  private emitter: EmitterLike | null;
  private spawnWaveFn: (entry: WaveEntry, waveIndex: number) => void;
  private getLiveEnemyCountFn: () => number;
  private purgeEnemiesFn: (reason: string) => void;
  private isPlayerDeadFn: () => boolean;
  private stuckTimeoutMs: number;

  private _phase: WavePhase = 'idle';
  private _waveIndex = -1;
  private waveElapsedMs = 0;
  private outcomeLocked = false;

  constructor(options: WaveDirectorOptions = {}) {
    this.waves = Array.isArray(options.waves) ? options.waves : [];
    this.emitter = options.emitter ?? null;
    this.spawnWaveFn = typeof options.spawnWave === 'function' ? options.spawnWave : () => undefined;
    this.getLiveEnemyCountFn =
      typeof options.getLiveEnemyCount === 'function' ? options.getLiveEnemyCount : () => 0;
    this.purgeEnemiesFn =
      typeof options.purgeEnemies === 'function' ? options.purgeEnemies : () => undefined;
    this.isPlayerDeadFn = typeof options.isPlayerDead === 'function' ? options.isPlayerDead : () => false;
    this.stuckTimeoutMs = Math.max(1000, options.stuckEnemyTimeoutMs ?? DEFAULT_STUCK_TIMEOUT_MS);
    this.countdown = new IntermissionCountdown({
      durationSeconds: options.intermissionSeconds ?? DEFAULT_INTERMISSION_SECONDS,
      emitter: this.emitter,
    });
  }

  get phase(): WavePhase {
    return this._phase;
  }

  get waveIndex(): number {
    return this._waveIndex;
  }

  /** 1-based display number for HUD; 0 before the first wave. */
  get waveNumber(): number {
    return this._waveIndex + 1;
  }

  get isOutcomeLocked(): boolean {
    return this.outcomeLocked;
  }

  /** Begin the game: run the first intermission (or win instantly if no waves). */
  begin(): void {
    if (this.outcomeLocked || this._phase !== 'idle') return;
    if (this.waves.length === 0) {
      this.triggerVictory();
      return;
    }
    this._phase = 'intermission';
    const first = this.waves[0];
    const secs = first?.intermissionSeconds ?? DEFAULT_INTERMISSION_SECONDS;
    this.showBanner('Get Ready');
    this.countdown.start(secs);
  }

  /** Frame update. Call with the real delta; do not call while paused. */
  update(deltaMs: number): void {
    if (this.outcomeLocked) return;
    const delta = Number.isFinite(deltaMs) ? Math.max(0, deltaMs) : 0;

    // Defeat check runs first every frame: if the player died on the same
    // frame the last enemy died, defeat takes priority.
    if (this.isPlayerDeadFn()) {
      this.triggerDefeat();
      return;
    }

    if (this._phase === 'intermission') {
      if (this.countdown.update(delta)) {
        this.startNextWave();
      }
      return;
    }

    if (this._phase === 'active') {
      this.waveElapsedMs += delta;
      const live = this.safeLiveCount();
      if (live <= 0) {
        this.completeCurrentWave();
        return;
      }
      if (this.waveElapsedMs >= this.stuckTimeoutMs) {
        // Enemies stuck unreachable: purge them, then re-check next frame.
        this.purgeEnemiesFn('stuck-timeout');
        emitSafe(this.emitter, WAVE_EVENTS.STUCK_ENEMIES_PURGED, this._waveIndex);
        this.waveElapsedMs = 0;
      }
    }
  }

  /** Force-clear the current wave (e.g. debug / scripted events). */
  forceClearWave(): void {
    if (this._phase !== 'active' || this.outcomeLocked) return;
    this.completeCurrentWave();
  }

  /** Skip the remaining intermission and start the wave immediately. */
  skipIntermission(): void {
    if (this._phase !== 'intermission' || this.outcomeLocked) return;
    this.countdown.skip();
    this.startNextWave();
  }

  private startNextWave(): void {
    if (this.outcomeLocked) return;
    const nextIndex = this._waveIndex + 1;
    // Guard against double wave-starts and out-of-range indices.
    if (this._phase === 'active' || nextIndex >= this.waves.length) {
      if (nextIndex >= this.waves.length) this.triggerVictory();
      return;
    }
    this._waveIndex = nextIndex;
    this._phase = 'active';
    this.waveElapsedMs = 0;
    const entry = this.waves[nextIndex];
    const label = entry?.label ?? `Wave ${nextIndex + 1}`;
    this.showBanner(label);
    emitSafe(this.emitter, WAVE_EVENTS.WAVE_STARTED, nextIndex, entry);
    try {
      this.spawnWaveFn(entry, nextIndex);
    } catch {
      // Spawner failure must not corrupt director state; treat the wave
      // as having zero enemies so clear detection resolves it next frame.
    }
  }

  private completeCurrentWave(): void {
    const clearedIndex = this._waveIndex;
    this._phase = 'intermission';
    emitSafe(this.emitter, WAVE_EVENTS.WAVE_CLEARED, clearedIndex);
    if (clearedIndex + 1 >= this.waves.length) {
      // Final wave cleared -> victory.
      this.triggerVictory();
      return;
    }
    const next = this.waves[clearedIndex + 1];
    const secs = next?.intermissionSeconds ?? DEFAULT_INTERMISSION_SECONDS;
    this.showBanner('Wave Cleared');
    this.countdown.start(secs);
  }

  private triggerVictory(): void {
    if (this.outcomeLocked) return;
    this.outcomeLocked = true;
    this._phase = 'victory';
    this.countdown.stop();
    this.showBanner('Victory');
    emitSafe(this.emitter, WAVE_EVENTS.VICTORY);
  }

  private triggerDefeat(): void {
    if (this.outcomeLocked) return;
    this.outcomeLocked = true;
    this._phase = 'defeat';
    this.countdown.stop();
    this.showBanner('Game Over');
    emitSafe(this.emitter, WAVE_EVENTS.DEFEAT);
  }

  private showBanner(text: string): void {
    emitSafe(this.emitter, WAVE_EVENTS.BANNER, text);
  }

  private safeLiveCount(): number {
    try {
      const n = this.getLiveEnemyCountFn();
      return Number.isFinite(n) ? Math.max(0, n) : 0;
    } catch {
      return 0;
    }
  }
}