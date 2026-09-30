import Phaser from 'phaser';
import { AUDIO_KEYS } from './keys';

export interface AudioManagerOptions {
  masterVolume?: number;
  muted?: boolean;
}

/**
 * AudioManager: thin, safe wrapper over scene.sound.
 * Missing/failed clips are skipped silently (with a one-time warning) so a
 * 404'd audio file never crashes gameplay.
 */
export class AudioManager {
  private scene: Phaser.Scene;
  private warned = new Set<string>();
  private masterVolume: number;
  private muted: boolean;

  constructor(scene: Phaser.Scene, options: AudioManagerOptions = {}) {
    this.scene = scene;
    this.masterVolume = Phaser.Math.Clamp(options.masterVolume ?? 0.8, 0, 1);
    this.muted = !!options.muted;
  }

  /** Play a catalog sfx key. No-op (with warning) if the clip is missing. */
  play(key: string, config: { volume?: number; rate?: number; detune?: number } = {}): Phaser.Sound.BaseSound | null {
    if (this.muted) return null;
    if (!this.exists(key)) {
      if (!this.warned.has(key)) {
        this.warned.add(key);
        console.warn(`[AudioManager] audio "${key}" not loaded — skipping playback`);
      }
      return null;
    }
    const volume = Phaser.Math.Clamp((config.volume ?? 1) * this.masterVolume, 0, 1);
    try {
      return this.scene.sound.play(key, {
        volume,
        rate: config.rate ?? 1,
        detune: config.detune ?? 0,
      });
    } catch (err) {
      console.warn(`[AudioManager] playback error for "${key}":`, err);
      return null;
    }
  }

  exists(key: string): boolean {
    if (AUDIO_KEYS.indexOf(key as never) === -1 && key !== '__any__') {
      // non-catalog keys are rejected to avoid arbitrary cache probing
      return false;
    }
    const cache = (this.scene as any).cache?.audio;
    return !!(cache && typeof cache.exists === 'function' && cache.exists(key));
  }

  setMasterVolume(v: number): void {
    this.masterVolume = Phaser.Math.Clamp(v, 0, 1);
  }

  getMasterVolume(): number {
    return this.masterVolume;
  }

  setMuted(muted: boolean): void {
    this.muted = muted;
    if (this.scene.sound && this.scene.sound.mute !== undefined) this.scene.sound.mute = muted;
  }

  isMuted(): boolean {
    return this.muted;
  }

  /** Stop every playing sound (used on scene shutdown / game over). */
  stopAll(): void {
    if (this.scene.sound && typeof this.scene.sound.stopAll === 'function') {
      this.scene.sound.stopAll();
    }
  }
}