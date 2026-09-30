/**
 * countdown.ts — the inter-wave countdown timer.
 *
 * Pure clock arithmetic with pause support. The director owns the clock and
 * calls `tick(nowMs)`; the countdown reports remaining time and completion.
 * Early-call simply forces completion.
 */

export interface CountdownSnapshot {
  /** True while the countdown is running. */
  active: boolean;
  /** Whole seconds remaining (never negative). */
  secondsLeft: number;
  /** Milliseconds remaining (never negative). */
  msLeft: number;
  /** 0..1 progress toward completion. */
  progress: number;
}

export class WaveCountdown {
  private durationMs: number;
  private endAtMs: number | null = null;
  private activeFlag = false;
  private pausedElapsedMs = 0;
  private pausedRemainingMs = 0;

  constructor(durationMs: number) {
    this.durationMs = Math.max(0, Math.floor(durationMs));
  }

  /** Begin (or restart) the countdown, ending at `nowMs + duration`. */
  begin(nowMs: number, durationMs?: number): void {
    if (typeof durationMs === 'number' && Number.isFinite(durationMs)) {
      this.durationMs = Math.max(0, Math.floor(durationMs));
    }
    this.endAtMs = nowMs + this.durationMs;
    this.activeFlag = this.durationMs > 0;
    this.pausedElapsedMs = 0;
    this.pausedRemainingMs = 0;
  }

  get active(): boolean {
    return this.activeFlag;
  }

  /** Pause the countdown; freezes remaining time. */
  pause(nowMs: number): void {
    if (!this.activeFlag || this.endAtMs === null) return;
    this.pausedRemainingMs = Math.max(0, this.endAtMs - nowMs);
    this.pausedElapsedMs += this.durationMs - this.pausedRemainingMs;
    this.activeFlag = false;
  }

  /** Resume a paused countdown from its frozen remaining time. */
  resume(nowMs: number): void {
    if (this.activeFlag || this.pausedRemainingMs <= 0) return;
    this.endAtMs = nowMs + this.pausedRemainingMs;
    this.activeFlag = true;
  }

  /** Early-call: force the countdown to complete immediately. */
  skip(): void {
    this.activeFlag = false;
    this.endAtMs = null;
    this.pausedRemainingMs = 0;
  }

  /** Cancel without completing (e.g. wave started by other means). */
  cancel(): void {
    this.activeFlag = false;
    this.endAtMs = null;
    this.pausedRemainingMs = 0;
    this.pausedElapsedMs = 0;
  }

  /** Advance the countdown; returns a snapshot for HUD rendering. */
  tick(nowMs: number): CountdownSnapshot {
    if (!this.activeFlag || this.endAtMs === null) {
      return { active: false, secondsLeft: 0, msLeft: 0, progress: 1 };
    }
    const msLeft = Math.max(0, this.endAtMs - nowMs);
    if (msLeft <= 0) {
      this.activeFlag = false;
      this.endAtMs = null;
      return { active: false, secondsLeft: 0, msLeft: 0, progress: 1 };
    }
    return {
      active: true,
      secondsLeft: Math.ceil(msLeft / 1000),
      msLeft,
      progress: Math.min(1, Math.max(0, 1 - msLeft / this.durationMs)),
    };
  }

  /** True when the countdown has finished (or was skipped). */
  get finished(): boolean {
    return !this.activeFlag;
  }

  /** Elapsed time including paused stretches, for analytics/tests. */
  get elapsedMs(): number {
    return this.pausedElapsedMs;
  }

  /** Reset to a pristine, inactive state. */
  reset(): void {
    this.cancel();
  }
}