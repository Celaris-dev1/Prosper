import Phaser from 'phaser';
import {
  AUDIO_CONSTANTS,
  AudioAssetProvider,
  AudioManagerOptions,
  MusicKey,
  SFX_KEYS,
  MUSIC_KEYS,
  SfxKey,
} from './constants';
import { MusicBackend, MusicManager } from './music';
import { SfxBackend, SfxManager } from './sfx';

/**
 * Aggregated audio backend. The AudioManager asks the backend whether Web
 * Audio is available and obtains concrete music/SFX backends from it.
 */
export interface AudioBackend {
  isWebAudioAvailable(): boolean;
  createMusicBackend(): MusicBackend;
  createSfxBackend(): SfxBackend;
}

/** No-op music backend used when Web Audio is unavailable. */
export class SilentMusicBackend implements MusicBackend {
  isAvailable(): boolean {
    return false;
  }
  play(): void {}
  stop(): void {}
  setVolume(): void {}
}

/** No-op SFX backend used when Web Audio is unavailable. */
export class SilentSfxBackend implements SfxBackend {
  isAvailable(): boolean {
    return false;
  }
  play(): void {}
}

/** Phaser-backed music backend. */
export class PhaserMusicBackend implements MusicBackend {
  private readonly sound: Phaser.Sound.BaseSoundManager;
  private current: Phaser.Sound.BaseSound | null = null;

  constructor(sound: Phaser.Sound.BaseSoundManager) {
    this.sound = sound;
  }

  isAvailable(): boolean {
    return this.sound !== null && this.sound.locked === false;
  }

  play(key: string, config?: { volume?: number; loop?: boolean }): void {
    this.current = this.sound.add(key, {
      volume: config?.volume ?? 1,
      loop: config?.loop ?? true,
    });
    this.current.play();
  }

  stop(key?: string): void {
    if (key !== undefined) {
      this.sound.stopByKey(key);
      return;
    }
    if (this.current !== null) {
      this.current.stop();
      this.current.destroy();
      this.current = null;
    }
  }

  setVolume(volume: number): void {
    if (this.current !== null) {
      this.current.setVolume(volume);
    }
  }
}

/** Phaser-backed SFX backend. */
export class PhaserSfxBackend implements SfxBackend {
  private readonly sound: Phaser.Sound.BaseSoundManager;

  constructor(sound: Phaser.Sound.BaseSoundManager) {
    this.sound = sound;
  }

  isAvailable(): boolean {
    return this.sound !== null && this.sound.locked === false;
  }

  play(key: string, config?: { volume?: number }): void {
    this.sound.play(key, { volume: config?.volume ?? 1 });
  }
}

/** Phaser implementation of the aggregated audio backend. */
export class PhaserAudioBackend implements AudioBackend {
  private readonly sound: Phaser.Sound.BaseSoundManager;

  constructor(sound: Phaser.Sound.BaseSoundManager) {
    this.sound = sound;
  }

  isWebAudioAvailable(): boolean {
    return typeof window !== 'undefined' && typeof window.AudioContext !== 'undefined';
  }

  createMusicBackend(): MusicBackend {
    return new PhaserMusicBackend(this.sound);
  }

  createSfxBackend(): SfxBackend {
    return new PhaserSfxBackend(this.sound);
  }
}

/**
 * High-level audio service. Initialises background music and sound effects
 * from assets provided by the asset loader, validates and clamps all volumes
 * to [0, 1], and degrades to silent mode when Web Audio is unavailable.
 */
export class AudioManager {
  private readonly music: MusicManager;
  private readonly sfx: SfxManager;
  private readonly silent: boolean;

  constructor(backend: AudioBackend, assetProvider: AudioAssetProvider, options: AudioManagerOptions = {}) {
    const webAudioAvailable = backend.isWebAudioAvailable();
    this.silent = !webAudioAvailable;

    if (this.silent) {
      console.warn('[audio] Web Audio API unavailable; entering silent mode');
      this.music = new MusicManager(
        new SilentMusicBackend(),
        options.musicVolume ?? AUDIO_CONSTANTS.DEFAULT_MUSIC_VOLUME,
      );
      this.sfx = new SfxManager(
        new SilentSfxBackend(),
        options.sfxVolume ?? AUDIO_CONSTANTS.DEFAULT_SFX_VOLUME,
      );
    } else {
      this.music = new MusicManager(
        backend.createMusicBackend(),
        options.musicVolume ?? AUDIO_CONSTANTS.DEFAULT_MUSIC_VOLUME,
      );
      this.sfx = new SfxManager(
        backend.createSfxBackend(),
        options.sfxVolume ?? AUDIO_CONSTANTS.DEFAULT_SFX_VOLUME,
      );
    }

    this.validateAssets(assetProvider);
  }

  /** Convenience factory wired to a Phaser scene's sound manager. */
  static fromScene(
    scene: Phaser.Scene,
    assetProvider: AudioAssetProvider,
    options: AudioManagerOptions = {},
  ): AudioManager {
    return new AudioManager(new PhaserAudioBackend(scene.sound), assetProvider, options);
  }

  playMusic(key: MusicKey): void {
    this.music.play(key);
  }

  stopMusic(): void {
    this.music.stop();
  }

  playSfx(key: SfxKey, volume?: number): boolean {
    return this.sfx.play(key, volume);
  }

  setMusicVolume(volume: number): void {
    this.music.setVolume(volume);
  }

  setSfxVolume(volume: number): void {
    this.sfx.setVolume(volume);
  }

  getMusicVolume(): number {
    return this.music.getVolume();
  }

  getSfxVolume(): number {
    return this.sfx.getVolume();
  }

  getCurrentMusicKey(): MusicKey | null {
    return this.music.getCurrentKey();
  }

  isSilent(): boolean {
    return this.silent;
  }

  /**
   * Verifies that every key referenced by the audio system exists in the
   * asset provider. Missing assets are logged as warnings; playback simply
   * no-ops for them at runtime.
   */
  private validateAssets(provider: AudioAssetProvider): void {
    const assets = provider.getAssets();
    const available = new Set(assets.map((asset) => asset.key));

    for (const key of Object.values(MUSIC_KEYS)) {
      if (!available.has(key)) {
        console.warn(`[audio] missing music asset: "${key}"`);
      }
    }
    for (const key of Object.values(SFX_KEYS)) {
      if (!available.has(key)) {
        console.warn(`[audio] missing sfx asset: "${key}"`);
      }
    }
  }
}