/**
 * Bastion Pass — Audio System
 * sfx.ts: plays one-shot sound effects through a Phaser sound manager,
 * validating keys against the loaded bank, capping overlapping identical
 * sounds, and applying mixer volumes.
 */

import type Phaser from 'phaser';
import { Mixer } from './mixer';
import {
  AUDIO_BANK_KEYS,
  type AudioBank,
  type AudioEvent,
  type ValidationOptions,
  validateEventMap,
} from './events_map';

/** Max simultaneous instances of the SAME key before new ones are dropped. */
export const DEFAULT_SFX_OVERLAP_CAP = 4;

export interface SfxOptions {
  mixer: Mixer;
  overlapCap?: number;
}

interface PlayingRecord {
  key: string;
  markerOrSound: Phaser.Sound.BaseSound;
}

export class SfxController implements AudioBank {
  private scene: Phaser.Scene | null = null;
  private mixer: Mixer;
  private overlapCap: number;
  private playing: PlayingRecord[] = [];

  constructor(options: SfxOptions) {
    if (!options || !options.mixer) throw new Error('SfxController requires a Mixer');
    this.mixer = options.mixer;
    this.overlapCap =
      typeof options.overlapCap === 'number' && options.overlapCap >= 1
        ? Math.floor(options.overlapCap)
        : DEFAULT_SFX_OVERLAP_CAP;
  }

  /** Attach to a scene; call from scene create(). */
  attach(scene: Phaser.Scene): void {
    this.scene = scene;
    // Prune finished sounds so the overlap cap tracks live instances only.
    scene.events.on(Phaser.Scenes.Events.UPDATE, this.prune, this);
    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, this.detach, this);
  }

  detach(): void {
    if (this.scene) {
      this.scene.events.off(Phaser.Scenes.Events.UPDATE, this.prune, this);
    }
    this.scene = null;
    this.playing = [];
  }

  private prune(): void {
    this.playing = this.playing.filter((p) => p.markerOrSound && p.markerOrSound.isPlaying);
  }

  /** AudioBank.has — true when the key exists in the loaded audio cache. */
  has(key: string): boolean {
    if (!this.scene) return false;
    try {
      return this.scene.cache.audio.exists(key);
    } catch {
      return false;
    }
  }

  /** Validate the whole event map against the currently loaded bank. */
  validateBank(options: ValidationOptions = {}): { totalEvents: number; validEvents: number; missingKeys: string[] } {
    const warn = typeof options.warn === 'function' ? options.warn : () => {};
    let valid = 0;
    const missing: string[] = [];
    for (const key of AUDIO_BANK_KEYS) {
      if (!this.has(key)) missing.push(key);
    }
    for (const event of Object.keys(EVENT_KEYS) as AudioEvent[]) {
      const key = EVENT_KEYS[event];
      if (this.has(key)) {
        valid += 1;
      } else {
        warn(`Missing audio key "${key}" for event "${event}"`);
      }
    }
    return { totalEvents: Object.keys(EVENT_KEYS).length, validEvents: valid, missingKeys: missing };
  }

  /** Play a raw bank key. Returns the sound, or null when missing/capped. */
  playKey(key: string, volume = 1, rate = 1): Phaser.Sound.BaseSound | null {
    if (!this.scene) return null;
    if (!this.has(key)) return null;
    this.prune();
    const live = this.playing.filter((p) => p.key === key).length;
    if (live >= this.overlapCap) return null;
    const effective = this.mixer.effective('sfx') * clamp01(volume);
    if (effective <= 0) return null;
    const sound = this.scene.sound.add(key, { volume: effective, rate });
    sound.play();
    this.playing.push({ key, markerOrSound: sound });
    return sound;
  }

  /** Play a mapped gameplay event. Unknown/missing events fail silently. */
  playEvent(event: AudioEvent, volume = 1, rate = 1): Phaser.Sound.BaseSound | null {
    const key = bindingFor(event);
    if (!key) return null;
    return this.playKey(key, volume, rate);
  }
}

function clamp01(value: number): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) return 1;
  return Math.min(1, Math.max(0, value));
}

import { bindingFor, EVENT_KEYS } from './events_map';

/** Backwards-compatible alias. */
export { SfxController as SfxPlayer };