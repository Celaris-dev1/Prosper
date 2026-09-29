import Phaser from 'phaser';
import { SFX_CONFIG, SfxKey, SfxCooldownManager, isValidSfxKey } from './sfx.ts';
import { MUSIC_CONFIG, MusicKey, isValidMusicKey } from './music.ts';

export interface AudioManagerOptions {
  masterVolume?: number;
  sfxVolume?: number;
  musicVolume?: number;
  muted?: boolean;
}

export interface PersistedAudioSettings {
  muted: boolean;
  masterVolume: number;
  sfxVolume: number;
  musicVolume: number;
}

const STORAGE_MUTE_KEY = 'slime_hopper_audio_mute';
const STORAGE_VOLUME_KEY = 'slime_hopper_audio_volumes';
const DEFAULT_MASTER = 1.0;
const DEFAULT_SFX = 0.8;
const DEFAULT_MUSIC = 0.5;

/**
 * Context-aware audio manager for Slime Hopper 4.
 * - Loads and plays SFX and music via Phaser.Sound
 * - Mute toggling with localStorage persistence
 * - Volume persistence (master/sfx/music)
 * - Cooldown-based throttling for SFX spam (rate limiting)
 * - Graceful degradation on unsupported browsers or missing assets
 */
export class AudioManager {
  private scene: Phaser.Scene | null = null;
  private sound: Phaser.Sound.BaseSoundManager | null = null;
  private cooldowns: SfxCooldownManager = new SfxCooldownManager();
  private currentMusic: Phaser.Sound.BaseSound | null = null;
  private currentMusicKey: MusicKey | null = null;
  private isMutedState: boolean = false;
  private masterVolume: number = DEFAULT_MASTER;
  private sfxVolume: number = DEFAULT_SFX;
  private musicVolume: number = DEFAULT_MUSIC;
  private isSupported: boolean = true;
  private isLocked: boolean = true;

  constructor(scene?: Phaser.Scene, options?: AudioManagerOptions) {
    if (scene) {
      this.attachScene(scene);
    }
    if (options) {
      if (typeof options.muted === 'boolean') this.isMutedState = options.muted;
      if (typeof options.masterVolume === 'number') this.masterVolume = this.clamp01(options.masterVolume);
      if (typeof options.sfxVolume === 'number') this.sfxVolume = this.clamp01(options.sfxVolume);
      if (typeof options.musicVolume === 'number') this.musicVolume = this.clamp01(options.musicVolume);
    }
    this.loadPersistedSettings();
    this.detectSupport();
  }

  attachScene(scene: Phaser.Scene): void {
    this.scene = scene;
    this.sound = scene.sound as unknown as Phaser.Sound.BaseSoundManager;
    this.detectSupport();
    this.applyMuteState();
    this.applyVolumeState();
    // Unlock audio on first interaction if locked
    if (this.sound && (this.sound as unknown as { locked?: boolean }).locked) {
      this.isLocked = true;
      this.sound.once(Phaser.Sound.Events.UNLOCKED, () => {
        this.isLocked = false;
      });
    } else {
      this.isLocked = false;
    }
  }

  private detectSupport(): void {
    try {
      if (!this.sound) {
        // No sound manager yet, assume supported until proven otherwise
        this.isSupported = true;
        return;
      }
      // Phaser sets sound.locked and sound.noAudio
      const noAudio = (this.sound as unknown as { noAudio?: boolean }).noAudio;
      const locked = (this.sound as unknown as { locked?: boolean }).locked;
      if (noAudio === true) {
        this.isSupported = false;
      } else {
        this.isSupported = true;
      }
      // Also check Web Audio / HTML5 Audio availability
      if (typeof window !== 'undefined' && !window.AudioContext && !(window as unknown as { webkitAudioContext?: unknown }).webkitAudioContext) {
        // HTML5 audio may still work, don't mark unsupported solely on this
      }
    } catch {
      this.isSupported = false;
    }
  }

  /** Preload all audio assets. Call from Scene.preload() */
  preloadAssets(scene: Phaser.Scene): void {
    try {
      for (const key of Object.keys(SFX_CONFIG) as SfxKey[]) {
        const def = SFX_CONFIG[key];
        if (!scene.cache.audio.exists(def.key)) {
          scene.load.audio(def.key, [def.path]);
        }
      }
      for (const key of Object.keys(MUSIC_CONFIG) as MusicKey[]) {
        const def = MUSIC_CONFIG[key];
        if (!scene.cache.audio.exists(def.key)) {
          scene.load.audio(def.key, [def.path]);
        }
      }
      // Gracefully handle missing files: set error handler
      scene.load.on(Phaser.Loader.Events.FILE_LOAD_ERROR, (file: { key: string }) => {
        console.warn(`[AudioManager] Failed to load audio: ${file.key}, degrading gracefully`);
      });
    } catch (e) {
      console.warn('[AudioManager] preloadAssets failed, degrading gracefully', e);
      this.isSupported = false;
    }
  }

  /** Play SFX with cooldown throttling and graceful degradation */
  playSfx(key: string, config?: { volume?: number; rate?: number; detune?: number }): boolean {
    // Input validation
    if (!key || typeof key !== 'string') return false;
    const sanitized = key.trim().toLowerCase();
    if (!isValidSfxKey(sanitized)) {
      console.warn(`[AudioManager] Invalid SFX key: ${key}`);
      return false;
    }
    const sfxKey = sanitized as SfxKey;

    // Rate limiting via cooldown
    if (!this.cooldowns.canPlay(sfxKey)) {
      return false;
    }

    if (!this.isSupported || this.isMutedState || !this.sound) {
      // Still mark cooldown to prevent spam even when muted/unsupported
      this.cooldowns.markPlayed(sfxKey);
      return false;
    }

    if (this.isLocked) {
      // Try to unlock silently, but don't throw
      this.cooldowns.markPlayed(sfxKey);
      return false;
    }

    try {
      const def = SFX_CONFIG[sfxKey];
      // Check if audio is decoded/available
      if (this.scene && !this.scene.cache.audio.exists(def.key)) {
        console.warn(`[AudioManager] SFX not loaded: ${def.key}`);
        this.cooldowns.markPlayed(sfxKey);
        return false;
      }
      const vol = this.clamp01(config?.volume ?? def.volume) * this.sfxVolume * this.masterVolume;
      const rate = config?.rate ?? def.rate;
      this.sound.play(def.key, {
        volume: this.isMutedState ? 0 : vol,
        rate: rate,
        detune: config?.detune ?? 0
      });
      this.cooldowns.markPlayed(sfxKey);
      return true;
    } catch (e) {
      console.warn(`[AudioManager] playSfx error for ${key}`, e);
      this.cooldowns.markPlayed(sfxKey);
      return false;
    }
  }

  /** Play background music, stopping previous track */
  playMusic(key: string, opts?: { loop?: boolean; volume?: number; fadeMs?: number }): boolean {
    if (!key || typeof key !== 'string') return false;
    const sanitized = key.trim().toLowerCase();
    if (!isValidMusicKey(sanitized)) {
      console.warn(`[AudioManager] Invalid music key: ${key}`);
      return false;
    }
    const musicKey = sanitized as MusicKey;

    if (!this.isSupported || !this.sound) {
      this.currentMusicKey = musicKey;
      return false;
    }

    try {
      const def = MUSIC_CONFIG[musicKey];
      if (this.scene && !this.scene.cache.audio.exists(def.key)) {
        console.warn(`[AudioManager] Music not loaded: ${def.key}`);
        return false;
      }

      // Stop current if same track already playing
      if (this.currentMusicKey === musicKey && this.currentMusic && (this.currentMusic as unknown as { isPlaying?: boolean }).isPlaying) {
        return true;
      }

      this.stopMusic(opts?.fadeMs ? opts.fadeMs : 0);

      const vol = this.clamp01(opts?.volume ?? def.volume) * this.musicVolume * this.masterVolume;
      const loop = opts?.loop ?? def.loop;

      // Use add then play for better control
      const music = this.sound.add(def.key, {
        volume: this.isMutedState ? 0 : vol,
        loop: loop,
        rate: def.rate
      }) as unknown as Phaser.Sound.BaseSound & { play: () => void; stop: () => void; setVolume: (v: number) => void };

      music.play();
      this.currentMusic = music as unknown as Phaser.Sound.BaseSound;
      this.currentMusicKey = musicKey;

      // Handle unlock case: if locked, resume on unlock
      if (this.isLocked && this.sound) {
        this.sound.once(Phaser.Sound.Events.UNLOCKED, () => {
          try {
            (music as unknown as { play: () => void }).play();
          } catch {}
        });
      }

      return true;
    } catch (e) {
      console.warn(`[AudioManager] playMusic error for ${key}`, e);
      return false;
    }
  }

  stopMusic(fadeMs: number = 0): void {
    if (!this.currentMusic) return;
    try {
      if (fadeMs > 0 && this.sound) {
        // Simple fade out via tween if scene available
        const music = this.currentMusic as unknown as { volume: number; setVolume: (v: number) => void; stop: () => void };
        if (this.scene && this.scene.tweens) {
          this.scene.tweens.add({
            targets: music,
            volume: 0,
            duration: fadeMs,
            onUpdate: () => {
              try {
                music.setVolume(music.volume);
              } catch {}
            },
            onComplete: () => {
              try {
                music.stop();
              } catch {}
            }
          });
        } else {
          (music as unknown as { stop: () => void }).stop();
        }
      } else {
        (this.currentMusic as unknown as { stop: () => void }).stop();
      }
    } catch (e) {
      console.warn('[AudioManager] stopMusic error', e);
    } finally {
      this.currentMusic = null;
      this.currentMusicKey = null;
    }
  }

  pauseMusic(): void {
    try {
      const m = this.currentMusic as unknown as { pause?: () => void; isPlaying?: boolean };
      if (m && m.pause && m.isPlaying) m.pause();
    } catch {}
  }

  resumeMusic(): void {
    if (this.isMutedState || !this.isSupported) return;
    try {
      const m = this.currentMusic as unknown as { resume?: () => void; isPaused?: boolean };
      if (m && m.resume && m.isPaused) m.resume();
      else if (this.currentMusicKey) this.playMusic(this.currentMusicKey);
    } catch {}
  }

  toggleMute(): boolean {
    this.setMuted(!this.isMutedState);
    return this.isMutedState;
  }

  setMuted(muted: boolean): void {
    const next = Boolean(muted);
    this.isMutedState = next;
    this.applyMuteState();
    this.persistSettings();
  }

  isMuted(): boolean {
    return this.isMutedState;
  }

  setMasterVolume(v: number): void {
    this.masterVolume = this.clamp01(v);
    this.applyVolumeState();
    this.persistSettings();
  }

  setSfxVolume(v: number): void {
    this.sfxVolume = this.clamp01(v);
    this.applyVolumeState();
    this.persistSettings();
  }

  setMusicVolume(v: number): void {
    this.musicVolume = this.clamp01(v);
    this.applyVolumeState();
    this.persistSettings();
  }

  getVolumes(): { master: number; sfx: number; music: number } {
    return { master: this.masterVolume, sfx: this.sfxVolume, music: this.musicVolume };
  }

  getCurrentMusicKey(): MusicKey | null {
    return this.currentMusicKey;
  }

  isAudioSupported(): boolean {
    return this.isSupported;
  }

  /** For UI HUD: returns persisted mute state */
  getMuteState(): boolean {
    return this.isMutedState;
  }

  private applyMuteState(): void {
    try {
      if (!this.sound) return;
      // Phaser global mute
      (this.sound as unknown as { mute?: boolean }).mute = this.isMutedState;
      if (this.currentMusic) {
        const m = this.currentMusic as unknown as { setMute?: (b: boolean) => void; setVolume: (v: number) => void };
        if (m.setMute) m.setMute(this.isMutedState);
        else if (this.currentMusicKey) {
          const def = MUSIC_CONFIG[this.currentMusicKey];
          const vol = def.volume * this.musicVolume * this.masterVolume;
          m.setVolume(this.isMutedState ? 0 : vol);
        }
      }
    } catch {}
  }

  private applyVolumeState(): void {
    try {
      if (!this.sound) return;
      (this.sound as unknown as { volume?: number }).volume = this.masterVolume;
      if (this.currentMusic && this.currentMusicKey && !this.isMutedState) {
        const def = MUSIC_CONFIG[this.currentMusicKey];
        const vol = def.volume * this.musicVolume * this.masterVolume;
        (this.currentMusic as unknown as { setVolume: (v: number) => void }).setVolume(vol);
      }
    } catch {}
  }

  private clamp01(v: number): number {
    if (typeof v !== 'number' || isNaN(v)) return 0;
    return Math.max(0, Math.min(1, v));
  }

  private loadPersistedSettings(): void {
    try {
      if (typeof window === 'undefined' || !window.localStorage) return;
      const muteRaw = window.localStorage.getItem(STORAGE_MUTE_KEY);
      if (muteRaw !== null) {
        this.isMutedState = muteRaw === 'true';
      }
      const volRaw = window.localStorage.getItem(STORAGE_VOLUME_KEY);
      if (volRaw) {
        const parsed = JSON.parse(volRaw) as Partial<PersistedAudioSettings>;
        if (typeof parsed.masterVolume === 'number') this.masterVolume = this.clamp01(parsed.masterVolume);
        if (typeof parsed.sfxVolume === 'number') this.sfxVolume = this.clamp01(parsed.sfxVolume);
        if (typeof parsed.musicVolume === 'number') this.musicVolume = this.clamp01(parsed.musicVolume);
      }
    } catch {
      // Gracefully degrade if localStorage unavailable (private mode, etc.)
    }
  }

  private persistSettings(): void {
    try {
      if (typeof window === 'undefined' || !window.localStorage) return;
      window.localStorage.setItem(STORAGE_MUTE_KEY, String(this.isMutedState));
      const payload: PersistedAudioSettings = {
        muted: this.isMutedState,
        masterVolume: this.masterVolume,
        sfxVolume: this.sfxVolume,
        musicVolume: this.musicVolume
      };
      window.localStorage.setItem(STORAGE_VOLUME_KEY, JSON.stringify(payload));
    } catch {
      // Gracefully degrade
    }
  }

  /** Cleanup on scene shutdown */
  destroy(): void {
    try {
      this.stopMusic();
    } catch {}
    this.cooldowns.reset();
    this.scene = null;
    this.sound = null;
  }

  /** Expose cooldown manager for testing */
  getCooldownManager(): SfxCooldownManager {
    return this.cooldowns;
  }
}

export default AudioManager;