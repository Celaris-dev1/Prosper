import Phaser from 'phaser';
import { Mixer, type MixerLevels } from './mixer';
import { SfxController } from './sfx';
import { MusicController, type MusicScene } from './music';
import { MuteToggle } from './mute_toggle';
import { isAudioEvent, bindingFor, type AudioEvent } from './events_map';

export interface AudioManagerOptions {
  mixerLevels?: Partial<MixerLevels>;
  overlapCap?: number;
  warn?: (message: string) => void;
}

/**
 * AudioManager is the single entry point for all game audio. It validates
 * requested keys/events against the loaded audio bank, plays SFX through the
 * SfxController (with an overlap cap), routes music through MusicController,
 * and owns the master mute toggle plus the browser autoplay-policy unlock
 * (resuming the WebAudio context on the first user gesture).
 */
export class AudioManager {
  private scene: Phaser.Scene;
  private mixer: Mixer;
  private sfx: SfxController;
  private music: MusicController;
  private muteToggle: MuteToggle;
  private warnedKeys: Set<string> = new Set();
  private warn: (message: string) => void;
  private unlocked: boolean = false;
  private unlockBound: () => void;

  constructor(scene: Phaser.Scene, options: AudioManagerOptions = {}) {
    this.scene = scene;
    this.mixer = new Mixer(options.mixerLevels);
    this.sfx = new SfxController({ mixer: this.mixer, overlapCap: options.overlapCap });
    this.music = new MusicController(this.mixer);
    this.muteToggle = new MuteToggle(this.mixer, this.sfx, this.music);
    this.warn =
      typeof options.warn === 'function'
        ? options.warn
        : (message: string) => {
            try {
              console.warn('[AudioManager]', message);
            } catch {
              /* console unavailable in some sandboxes */
            }
          };

    // Autoplay policy: browsers start the WebAudio context suspended until a
    // user gesture. Hook the first pointerdown/keydown to resume it.
    this.unlockBound = () => this.unlock();
    const target: any = typeof document !== 'undefined' ? document : null;
    if (target && typeof target.addEventListener === 'function') {
      target.addEventListener('pointerdown', this.unlockBound, { once: true });
      target.addEventListener('keydown', this.unlockBound, { once: true });
    }

    this.sfx.attach(scene);
    this.music.attach(scene);
  }

  /** Resume the WebAudio context (idempotent). */
  unlock(): void {
    if (this.unlocked) return;
    this.unlocked = true;
    try {
      const ctx = (this.scene.sound as unknown as { context?: AudioContext })?.context;
      if (ctx && typeof ctx.resume === 'function' && ctx.state !== 'running') {
        void ctx.resume();
      }
    } catch {
      /* context unavailable — fail silently */
    }
  }

  /** Warn once per missing key, then fail silently. */
  private warnMissing(key: string): void {
    if (this.warnedKeys.has(key)) return;
    this.warnedKeys.add(key);
    this.warn(`Audio key "${key}" is not loaded; skipping.`);
  }

  /** Play a raw bank key. Returns false when missing or capped. */
  playKey(key: string, volume = 1, rate = 1): boolean {
    if (!this.sfx.has(key)) {
      this.warnMissing(key);
      return false;
    }
    return this.sfx.playKey(key, volume, rate) !== null;
  }

  /** Play a mapped gameplay/menu event. Unknown events fail silently. */
  playEvent(event: AudioEvent, volume = 1, rate = 1): boolean {
    if (!isAudioEvent(event)) {
      this.warn(`Unknown audio event "${String(event)}".`);
      return false;
    }
    const key = bindingFor(event);
    if (!this.sfx.has(key)) {
      this.warnMissing(key);
      return false;
    }
    return this.sfx.playKey(key, volume, rate) !== null;
  }

  /** Start (or switch to) the ambient loop for a scene. */
  playMusic(scene: MusicScene): void {
    this.music.playForScene(scene);
  }

  stopMusic(): void {
    this.music.stop();
  }

  /** Toggle master mute; returns the new muted state. */
  toggleMute(): boolean {
    return this.muteToggle.toggle();
  }

  setMuted(muted: boolean): void {
    this.muteToggle.setMuted(muted);
  }

  isMuted(): boolean {
    return this.muteToggle.isMuted();
  }

  setVolume(channel: 'master' | 'sfx' | 'music', value: number): void {
    this.mixer.setVolume(channel, value);
  }

  getVolume(channel: 'master' | 'sfx' | 'music'): number {
    return this.mixer.getVolume(channel);
  }

  /** Validate the event map against the loaded bank. */
  validateBank(): { totalEvents: number; validEvents: number; missingKeys: string[] } {
    return this.sfx.validateBank({ warn: this.warn });
  }

  /** Tear down listeners; safe to call from scene shutdown. */
  destroy(): void {
    const target: any = typeof document !== 'undefined' ? document : null;
    if (target && typeof target.removeEventListener === 'function') {
      target.removeEventListener('pointerdown', this.unlockBound);
      target.removeEventListener('keydown', this.unlockBound);
    }
    this.music.detach();
    this.sfx.detach();
  }
}