import { AUDIO_CONSTANTS, SfxKey } from './constants';

/**
 * Backend abstraction for playing sound effects. Implementations wrap
 * Phaser's sound manager or a silent no-op when Web Audio is unavailable.
 */
export interface SfxBackend {
  isAvailable(): boolean;
  play(key: string, config?: { volume?: number }): void;
}

/**
 * Plays sound effects with a hard rate limit (MAX_SFX_PER_SECOND) to prevent
 * audio spam. All volumes are clamped to [0, 1]; out-of-range values are
 * logged before clamping.
 */
export class SfxManager {
  private readonly backend: SfxBackend;
  private volume: number;
  private playTimestamps: number[] = [];

  constructor(backend: SfxBackend, volume: number = AUDIO_CONSTANTS.DEFAULT_SFX_VOLUME) {
    this.backend = backend;
    this.volume = this.clampVolume(volume);
  }

  /**
   * Attempts to play a sound effect. Returns false when the backend is
   * unavailable or the per-second rate limit has been reached.
   */
  play(key: SfxKey, volumeOverride?: number): boolean {
    if (!this.backend.isAvailable()) {
      return false;
    }
    if (!this.allowPlayback()) {
      console.warn(`[audio] sfx rate limit exceeded; dropping "${key}"`);
      return false;
    }
    const volume = this.clampVolume(volumeOverride ?? this.volume);
    this.backend.play(key, { volume });
    return true;
  }

  setVolume(volume: number): void {
    this.volume = this.clampVolume(volume);
  }

  getVolume(): number {
    return this.volume;
  }

  /** Number of SFX plays accepted within the current sliding window. */
  getRecentPlayCount(): number {
    const now = Date.now();
    this.pruneTimestamps(now);
    return this.playTimestamps.length;
  }

  private allowPlayback(): boolean {
    const now = Date.now();
    this.pruneTimestamps(now);
    if (this.playTimestamps.length >= AUDIO_CONSTANTS.MAX_SFX_PER_SECOND) {
      return false;
    }
    this.playTimestamps.push(now);
    return true;
  }

  private pruneTimestamps(now: number): void {
    this.playTimestamps = this.playTimestamps.filter(
      (t) => now - t < AUDIO_CONSTANTS.SFX_RATE_LIMIT_WINDOW_MS,
    );
  }

  private clampVolume(volume: number): number {
    if (volume < AUDIO_CONSTANTS.MIN_VOLUME || volume > AUDIO_CONSTANTS.MAX_VOLUME) {
      console.warn(`[audio] sfx volume ${volume} out of bounds; clamped to [0,1]`);
    }
    return Math.min(AUDIO_CONSTANTS.MAX_VOLUME, Math.max(AUDIO_CONSTANTS.MIN_VOLUME, volume));
  }
}