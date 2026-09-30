/**
 * Wave Director event names and a tiny typed emitter.
 *
 * The WaveDirector never touches the DOM or Phaser directly for signalling;
 * it emits through whatever emitter the integrator wires in (typically a
 * Phaser.Scene's `events` EventEmitter, which satisfies EmitterLike).
 */

export const WAVE_EVENTS = {
  /** Emitted when the intermission countdown ticks. Payload: seconds remaining. */
  INTERMISSION_TICK: 'wave:intermission-tick',
  /** Emitted when the intermission ends. Payload: the wave index about to start. */
  INTERMISSION_END: 'wave:intermission-end',
  /** Emitted when a wave actually starts. Payload: the wave index (0-based). */
  WAVE_STARTED: 'wave:started',
  /** Emitted when a wave is cleared. Payload: the wave index that was cleared. */
  WAVE_CLEARED: 'wave:cleared',
  /** Emitted when the wave table is exhausted -> player wins. */
  VICTORY: 'wave:victory',
  /** Emitted when the player dies -> player loses. */
  DEFEAT: 'wave:defeat',
  /** Emitted when stuck enemies are auto-killed after the safety timer. */
  STUCK_ENEMIES_PURGED: 'wave:stuck-purged',
  /** Emitted when a banner should be shown. Payload: banner text. */
  BANNER: 'wave:banner',
} as const;

export type WaveEventName = (typeof WAVE_EVENTS)[keyof typeof WAVE_EVENTS];

/** Minimal emitter contract satisfied by Phaser.Events.EventEmitter. */
export interface EmitterLike {
  emit(event: string, ...args: unknown[]): unknown;
  on(event: string, fn: (...args: any[]) => void, context?: unknown): unknown;
  off?(event: string, fn: (...args: any[]) => void, context?: unknown): unknown;
}

/** Safe emit: never throws if the emitter is missing or misbehaves. */
export function emitSafe(emitter: EmitterLike | null | undefined, event: string, ...args: unknown[]): void {
  if (!emitter || typeof emitter.emit !== 'function') return;
  try {
    emitter.emit(event, ...args);
  } catch {
    // A broken listener must never stall wave progression.
  }
}