import { WAVE_EVENTS, EmitterLike, emitSafe } from './events';

export interface IntermissionCountdownOptions {
  /** Seconds to wait between waves. */
  durationSeconds?: number;
  /** Emitter for tick/end events. */
  emitter?: EmitterLike | null;
}

/**
 * Frame-driven intermission countdown. Pause-safe: the caller passes the
 * real (unpaused) delta each frame; while paused the director simply does
 * not call update(), so no drift occurs across a pause/resume cycle.
 */
export class IntermissionCountdown {
  readonly durationSeconds: number;
  private emitter: EmitterLike | null;
  private remainingMs: number;
  private running = false;
  private lastWholeSecond: number;

  constructor(options: IntermissionCountdownOptions = {}) {
    this.durationSeconds = Math.max(0, Math.floor(options.durationSeconds ?? 4));
    this.emitter = options.emitter ?? null;
    this.remainingMs = this.durationSeconds * 1000;
    this.lastWholeSecond = this.durationSeconds;
  }

  get isRunning(): boolean {
    return this.running;
  }

  get secondsRemaining(): number {
    return Math.ceil(this.remainingMs / 1000);
  }

  start(durationSeconds?: number): void {
    const secs = Math.max(0, Math.floor(durationSeconds ?? this.durationSeconds));
    this.remainingMs = secs * 1000;
    this.lastWholeSecond = secs;
    this.running = secs > 0;
    if (!this.running) {
      emitSafe(this.emitter, WAVE_EVENTS.INTERMISSION_END);
    } else {
      emitSafe(this.emitter, WAVE_EVENTS.INTERMISSION_TICK, secs);
    }
  }

  /** Advance by delta ms. Returns true on the frame the countdown finishes. */
  update(deltaMs: number): boolean {
    if (!this.running) return false;
    const delta = Number.isFinite(deltaMs) ? Math.max(0, deltaMs) : 0;
    this.remainingMs -= delta;
    const whole = this.secondsRemaining;
    if (whole !== this.lastWholeSecond && whole > 0) {
      this.lastWholeSecond = whole;
      emitSafe(this.emitter, WAVE_EVENTS.INTERMISSION_TICK, whole);
    }
    if (this.remainingMs <= 0) {
      this.running = false;
      this.remainingMs = 0;
      emitSafe(this.emitter, WAVE_EVENTS.INTERMISSION_END);
      return true;
    }
    return false;
  }

  /** Force-finish (e.g. player pressed a "skip" key). */
  skip(): void {
    if (!this.running) return;
    this.remainingMs = 0;
    this.running = false;
    emitSafe(this.emitter, WAVE_EVENTS.INTERMISSION_END);
  }

  stop(): void {
    this.running = false;
  }
}