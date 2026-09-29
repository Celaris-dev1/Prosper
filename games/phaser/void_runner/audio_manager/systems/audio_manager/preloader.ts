// Preloader: queues every audio asset from constants into a Phaser loader
// during the boot scene, with per-file error fallback so one missing file
// never blocks the rest of the boot.

import { AUDIO_ASSETS } from './constants';

/** Structural subset of Phaser.Loader.LoaderPlugin we rely on. */
export interface LoaderLike {
  audio(key: string, urls: string | string[]): unknown;
}

export interface PreloadHandlers {
  onFileError?: (key: string) => void;
}

export class AudioPreloader {
  private loader: LoaderLike;
  private handlers: PreloadHandlers;
  private failed = new Set<string>();
  private queued = new Set<string>();

  constructor(loader: LoaderLike, handlers: PreloadHandlers = {}) {
    if (!loader) throw new Error('AudioPreloader requires a loader');
    this.loader = loader;
    this.handlers = handlers;
  }

  /** Queue every asset in AUDIO_ASSETS. Safe to call once per boot. */
  preloadAll(): string[] {
    const keys: string[] = [];
    for (const key of Object.keys(AUDIO_ASSETS)) {
      if (this.queued.has(key)) continue;
      this.queued.add(key);
      this.loader.audio(key, AUDIO_ASSETS[key]);
      keys.push(key);
    }
    return keys;
  }

  /** Called from the scene's load error event for a given file key. */
  reportError(key: string): void {
    this.failed.add(key);
    this.handlers.onFileError?.(key);
  }

  /** True when `key` failed to load — callers use this for silent fallback. */
  hasFailed(key: string): boolean {
    return this.failed.has(key);
  }

  failedKeys(): string[] {
    return Array.from(this.failed);
  }

  /** Wire a Phaser scene's loader error events to this preloader. */
  attachToScene(scene: { load: LoaderLike; load?: { on: (ev: string, cb: (f: { key: string }) => void) => void } }): void {
    try {
      (scene.load as any)?.on?.('loaderror', (file: { key: string }) => {
        this.reportError(file?.key ?? '');
      });
    } catch {
      /* loader without event emitter — errors surface via hasFailed stays empty */
    }
  }
}