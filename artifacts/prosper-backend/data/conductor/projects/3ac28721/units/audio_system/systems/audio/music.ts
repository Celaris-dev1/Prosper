import { AUDIO_CONSTANTS, MusicKey } from './constants';

/**
 * Backend abstraction for background music. Implementations wrap Phaser's
 * sound manager or a silent no-op when Web Audio is unavailable.
 */
export interface MusicBackend {
  isAvailable(): boolean;
  play(key: string, config?: { volume?: number; loop?: boolean }): void;
  stop(key?: string): void;
  setVolume(volume: number): void;
}

/**
 * Manages a single background music track. Starting a new track stops the
 * previous one. All volumes are clamped to [0, 1]; out-of-range values are
 * logged before clamping.
 */
export class MusicManager {
  private readonly backend: MusicBackend;
  private volume: number;
  private currentKey: MusicKey | null = null;

  constructor(backend: MusicBackend, volume: number = AUDIO_CONSTANTS.DEFAULT_MUSIC_VOLUME) {
    this.backend = backend;
    this.volume = this.clampVolume(volume);
  }

  play(key: MusicKey): void {
    if (!this.backend.isAvailable()) {
      return;
    }
    this.stop();
    this.currentKey = key;
    this.backend.play(key, { volume: this.volume, loop: true });
  }

  stop(): void {
    if (this.currentKey !== null) {
      this.backend.stop(this.currentKey);
      this.currentKey = null;
    }
  }

  setVolume(volume: number): void {
    this.volume = this.clampVolume(volume);
    this.backend.setVolume(this.volume);
  }

  getVolume(): number {
    return this.volume;
  }

  getCurrentKey(): MusicKey | null {
    return this.currentKey;
  }

  private clampVolume(volume: number): number {
    if (volume < AUDIO_CONSTANTS.MIN_VOLUME || volume > AUDIO_CONSTANTS.MAX_VOLUME) {
      console.warn(`[audio] music volume ${volume} out of bounds; clamped to [0,1]`);
    }
    return Math.min(AUDIO_CONSTANTS.MAX_VOLUME, Math.max(AUDIO_CONSTANTS.MIN_VOLUME, volume));
  }
}