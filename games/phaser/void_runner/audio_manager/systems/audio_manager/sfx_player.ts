// SfxPlayer: wraps a Phaser-ish sound manager with overlap limiting, missing
// asset fallback and mute handling. Deliberately has no import-time Phaser
// dependency so it can run in tests with a stub manager.

import {
  clampVolume,
  isKnownSfxKey,
  MASTER_VOLUME,
  MAX_CONCURRENT_SAME_KEY,
  minIntervalFor,
  MUTE_STORAGE_KEY,
  volumeFor,
} from './constants';

/** Structural subset of Phaser.Sound.BaseSoundManager we rely on. */
export interface SoundManagerLike {
  play(key: string, config?: { volume?: number; mute?: boolean }): unknown;
  stopAll?(): void;
  getAll?(): Array<{ key: string; stop?(): void }>;
}

export interface SfxPlayerOptions {
  sound: SoundManagerLike;
  /** Returns true when the audio for `key` is loaded and playable. */
  exists?: (key: string) => boolean;
  /** Storage shim for mute persistence; defaults to window.localStorage. */
  storage?: Storage | null;
  now?: () => number;
}

export class SfxPlayer {
  private sound: SoundManagerLike;
  private existsFn: (key: string) => boolean;
  private storage: Storage | null;
  private nowFn: () => number;
  private lastPlayedAt = new Map<string, number>();
  private activeCounts = new Map<string, number>();
  private muted = false;

  constructor(opts: SfxPlayerOptions) {
    if (!opts || !opts.sound) throw new Error('SfxPlayer requires a sound manager');
    this.sound = opts.sound;
    this.existsFn = opts.exists ?? (() => true);
    this.storage = opts.storage === undefined ? safeLocalStorage() : opts.storage;
    this.nowFn = opts.now ?? (() => Date.now());
    this.muted = this.readStoredMute();
  }

  /** Plays a known SFX key. Returns true if a sound actually started. */
  play(key: string, volumeOverride?: number): boolean {
    if (this.muted) return false;
    if (!isKnownSfxKey(key)) return false; // reject unknown/arbitrary keys
    if (!this.existsFn(key)) return false; // missing asset: silent fallback

    const now = this.nowFn();
    const minInterval = minIntervalFor(key);
    const last = this.lastPlayedAt.get(key) ?? -Infinity;
    if (now - last < minInterval) return false; // rapid overlap guard

    this.lastPlayedAt.set(key, now);
    this.trimActive(key);

    const vol = clampVolume(
      (typeof volumeOverride === 'number' && Number.isFinite(volumeOverride)
        ? volumeOverride
        : volumeFor(key)) * MASTER_VOLUME,
    );
    try {
      this.sound.play(key, { volume: vol });
      this.activeCounts.set(key, (this.activeCounts.get(key) ?? 0) + 1);
      return true;
    } catch {
      return false; // decode failure or locked audio context: never crash gameplay
    }
  }

  /** Stop every playing sound (scene transitions). */
  stopAll(): void {
    this.lastPlayedAt.clear();
    this.activeCounts.clear();
    try {
      this.sound.stopAll?.();
    } catch {
      /* manager may already be torn down */
    }
  }

  isMuted(): boolean {
    return this.muted;
  }

  /** Toggles mute and persists the new state. Returns the new muted value. */
  toggleMute(): boolean {
    return this.setMuted(!this.muted);
  }

  setMuted(muted: boolean): boolean {
    this.muted = !!muted;
    this.writeStoredMute(this.muted);
    return this.muted;
  }

  /** How many instances of `key` we believe are still alive. */
  activeCount(key: string): number {
    return this.activeCounts.get(key) ?? 0;
  }

  private trimActive(key: string): void {
    const count = this.activeCounts.get(key) ?? 0;
    if (count < MAX_CONCURRENT_SAME_KEY) return;
    // Stop the oldest instances via the manager if it exposes them.
    try {
      const all = this.sound.getAll?.() ?? [];
      const mine = all.filter((s) => s && s.key === key);
      const excess = Math.max(0, count - MAX_CONCURRENT_SAME_KEY + 1);
      for (let i = 0; i < excess && i < mine.length; i++) mine[i].stop?.();
    } catch {
      /* best effort */
    }
    this.activeCounts.set(key, Math.min(count, MAX_CONCURRENT_SAME_KEY - 1));
  }

  private readStoredMute(): boolean {
    try {
      return this.storage?.getItem(MUTE_STORAGE_KEY) === '1';
    } catch {
      return false;
    }
  }

  private writeStoredMute(muted: boolean): void {
    try {
      this.storage?.setItem(MUTE_STORAGE_KEY, muted ? '1' : '0');
    } catch {
      /* storage blocked (private mode) — mute still applies for this session */
    }
  }
}

function safeLocalStorage(): Storage | null {
  try {
    return typeof localStorage !== 'undefined' ? localStorage : null;
  } catch {
    return null;
  }
}