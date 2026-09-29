// AudioManager: the unit's public facade. Owns the SfxPlayer, the preloader
// and mute state, and is what integration_pass wires into the boot scene.

import { AUDIO_ASSETS, clampVolume, isKnownSfxKey, MASTER_VOLUME, MUSIC_VOLUME } from './constants';
import { AudioPreloader, type LoaderLike } from './preloader';
import { SfxPlayer, type SoundManagerLike } from './sfx_player';

export { AUDIO_ASSETS, SFX_VOLUMES, SFX_KEYS, MUTE_STORAGE_KEY, isKnownSfxKey, clampVolume } from './constants';
export { AudioPreloader } from './preloader';
export type { LoaderLike } from './preloader';
export { SfxPlayer } from './sfx_player';
export type { SoundManagerLike, SfxPlayerOptions } from './sfx_player';

export interface AudioManagerOptions {
  sound: SoundManagerLike;
  loader?: LoaderLike;
  audioExists?: (key: string) => boolean;
  storage?: Storage | null;
}

export class AudioManager {
  private player: SfxPlayer;
  private preloader: AudioPreloader | null = null;
  private musicKey: string | null = null;
  private musicVolume = MUSIC_VOLUME;

  constructor(opts: AudioManagerOptions) {
    if (!opts || !opts.sound) throw new Error('AudioManager requires a sound manager');
    this.player = new SfxPlayer({
      sound: opts.sound,
      exists: opts.audioExists ?? (() => true),
      storage: opts.storage,
    });
    if (opts.loader) this.preloader = new AudioPreloader(opts.loader);
  }

  /** Queue all SFX assets during the boot scene's preload(). */
  preloadAll(): string[] {
    if (!this.preloader) return [];
    return this.preloader.preloadAll();
  }

  /** Attach loader error handling so missing files degrade silently. */
  attachLoader(loader: LoaderLike & { on?: (ev: string, cb: (f: { key: string }) => void) => void }): void {
    this.preloader = new AudioPreloader(loader);
    this.preloader.attachToScene({ load: loader } as any);
  }

  /** Play a known SFX key; returns true when a sound actually started. */
  play(key: string, volumeOverride?: number): boolean {
    return this.player.play(key, volumeOverride);
  }

  /** Convenience wrappers used across scenes. */
  playLaser(): boolean { return this.play('sfx_laser'); }
  playEnemyLaser(): boolean { return this.play('sfx_enemy_laser'); }
  playExplode(): boolean { return this.play('sfx_explode'); }
  playPowerup(): boolean { return this.play('sfx_powerup'); }
  playHurt(): boolean { return this.play('sfx_hurt'); }
  playLose(): boolean { return this.play('sfx_lose'); }
  playSelect(): boolean { return this.play('sfx_select'); }

  /** Start looping background music if the key is loaded. */
  playMusic(sound: SoundManagerLike & { play(key: string, cfg: Record<string, unknown>): unknown }, key: string): boolean {
    if (this.player.isMuted() || !isKnownSfxKey(key)) return false;
    try {
      sound.play(key, { loop: true, volume: clampVolume(this.musicVolume * MASTER_VOLUME) });
      this.musicKey = key;
      return true;
    } catch {
      return false;
    }
  }

  stopMusic(sound: SoundManagerLike): void {
    try {
      sound.stopAll?.();
      this.musicKey = null;
    } catch {
      /* already torn down */
    }
  }

  /** Stop all SFX on scene transitions (title_screen <-> game <-> game_over). */
  stopAll(): void {
    this.player.stopAll();
  }

  isMuted(): boolean { return this.player.isMuted(); }
  toggleMute(): boolean { return this.player.toggleMute(); }
  setMuted(muted: boolean): boolean { return this.player.setMuted(muted); }

  /** True when the asset key exists in the manifest (regardless of load state). */
  knowsKey(key: string): boolean { return isKnownSfxKey(key); }
  assetPath(key: string): string | null { return (AUDIO_ASSETS as Record<string, string>)[key] ?? null; }
}