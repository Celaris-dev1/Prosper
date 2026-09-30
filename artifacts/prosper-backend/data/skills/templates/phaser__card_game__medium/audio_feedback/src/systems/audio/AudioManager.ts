import Phaser from 'phaser';
import { getSfxEntry, getSfxKeys } from './SfxRegistry';

export interface AudioManagerConfig {
  masterVolume?: number;
  throttleMs?: number;
}

/**
 * AudioManager: plays SFX via Phaser's sound manager with:
 * - graceful degradation when the audio context is locked (autoplay policy):
 *   starts muted; the first user gesture unlocks it via `unlock()`;
 * - per-key throttling so overlapping SFX don't stack into noise;
 * - missing audio keys are skipped silently (checked against cache).
 */
export class AudioManager {
  private scene: Phaser.Scene;
  private masterVolume: number;
  private throttleMs: number;
  private lastPlayed = new Map<string, number>();
  private locked = true;
  private muted = false;

  constructor(scene: Phaser.Scene, config: AudioManagerConfig = {}) {
    this.scene = scene;
    this.masterVolume = Phaser.Math.Clamp(config.masterVolume ?? 0.5, 0, 1);
    this.throttleMs = Math.max(0, config.throttleMs ?? 60);

    // Detect whether the browser audio context is already running (e.g. a
    // gesture happened before this scene was created).
    const ctx: any = (this.scene.sound as any).context;
    if (ctx && ctx.state === 'running') this.locked = false;

    // Any pointer or key input counts as the user gesture that unlocks audio.
    this.scene.input.on(Phaser.Input.Events.POINTER_DOWN, this.unlock, this);
    this.scene.input.keyboard?.on('keydown', this.unlock, this);
    // Phaser emits this once the WebAudio context resumes after a gesture.
    this.scene.sound.once(Phaser.Sound.Events.UNLOCKED, () => {
      this.locked = false;
    });
    this.scene.sound.on(Phaser.Sound.Events.UNLOCKED, () => {
      this.locked = false;
    });
  }

  /** Called on first user gesture; resumes the audio context if locked. */
  unlock(): void {
    if (!this.locked) return;
    try {
      this.scene.sound.unlockAudio();
      const ctx: any = (this.scene.sound as any).context;
      if (ctx && typeof ctx.resume === 'function') ctx.resume();
      this.locked = false;
    } catch {
      // Still locked; stays muted until the browser allows playback.
    }
  }

  /** True while the browser audio context has not yet been unlocked. */
  isLocked(): boolean {
    return this.locked;
  }

  setMasterVolume(volume: number): void {
    this.masterVolume = Phaser.Math.Clamp(volume, 0, 1);
    if (this.scene.sound.volume !== this.masterVolume) {
      this.scene.sound.setVolume(this.masterVolume);
    }
  }

  getMasterVolume(): number {
    return this.masterVolume;
  }

  setMuted(muted: boolean): void {
    this.muted = muted;
    this.scene.sound.mute = muted;
  }

  isMuted(): boolean {
    return this.muted;
  }

  /**
   * Play a logical SFX name. Unknown names, missing audio cache entries,
   * locked audio contexts, and throttled repeats are all skipped silently.
   */
  play(name: string): void {
    if (this.locked || this.muted) return;

    const entry = getSfxEntry(name);
    if (!entry) return;

    // Graceful degradation: skip keys that were never loaded into cache.
    if (!this.scene.cache.audio.exists(entry.key)) return;

    const now = this.scene.time.now;
    const last = this.lastPlayed.get(entry.key) ?? -Infinity;
    const throttle = Math.max(this.throttleMs, entry.throttleMs);
    if (now - last < throttle) return;

    this.lastPlayed.set(entry.key, now);
    try {
      this.scene.sound.play(entry.key, { volume: entry.volume });
    } catch {
      // Playback can fail transiently (e.g. context suspended); skip silently.
    }
  }

  /** All Phaser audio cache keys this manager may play (for preload checks). */
  keys(): string[] {
    return getSfxKeys();
  }

  destroy(): void {
    this.scene.input.off(Phaser.Input.Events.POINTER_DOWN, this.unlock, this);
    this.scene.input.keyboard?.off('keydown', this.unlock, this);
    this.scene.sound.off(Phaser.Sound.Events.UNLOCKED);
    this.lastPlayed.clear();
  }
}