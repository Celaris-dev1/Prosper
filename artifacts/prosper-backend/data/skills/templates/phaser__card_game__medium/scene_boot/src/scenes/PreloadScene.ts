import Phaser from 'phaser';
import {
  ASSET_MANIFEST,
  validateManifest,
  type ManifestEntry,
} from '../assets/AssetManifest';
import { PlaceholderFactory } from '../assets/PlaceholderFactory';

export interface PreloadCallbacks {
  onProgress?: (pct: number) => void;
  onFileError?: (key: string) => void;
  onComplete?: (failedKeys: string[]) => void;
}

const MAX_RETRIES = 2;

/**
 * Reusable load pipeline: double-load prevention, key-collision detection,
 * retry logic for flaky loads, and placeholder fallback for hard failures.
 * Driven by a host Phaser.Scene's preload/create lifecycle.
 */
export class PreloadScene {
  private scene: Phaser.Scene;
  private failed: Map<string, number> = new Map(); // key -> retry count
  private queued: boolean = false;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  /** Queue every manifest asset. Call from the host scene's preload(). */
  loadAll(callbacks: PreloadCallbacks = {}): void {
    const validation = validateManifest();
    if (!validation.valid) {
      console.warn('[PreloadScene] manifest issues:', validation.errors, 'duplicates:', validation.duplicates);
    }

    this.scene.load.on('progress', (pct: number) => {
      if (callbacks.onProgress) callbacks.onProgress(pct);
    });

    this.scene.load.on('loaderror', (file: Phaser.Loader.File) => {
      const key = file.key;
      const retries = this.failed.get(key) ?? 0;
      this.failed.set(key, retries + 1);
      if (callbacks.onFileError) callbacks.onFileError(key);
      console.warn(`[PreloadScene] failed to load "${key}" (attempt ${retries + 1}).`);
    });

    this.scene.load.once('complete', () => {
      const failedKeys = Array.from(this.failed.keys());
      if (callbacks.onComplete) callbacks.onComplete(failedKeys);
    });

    for (const entry of ASSET_MANIFEST) {
      this.queueEntry(entry);
    }
  }

  /** Queue a single entry with double-load prevention. */
  private queueEntry(entry: ManifestEntry): void {
    const alreadyLoaded =
      entry.type === 'image'
        ? this.scene.textures.exists(entry.key)
        : this.scene.cache.audio.exists(entry.key);
    if (alreadyLoaded) {
      console.warn(`[PreloadScene] skipping double-load of "${entry.key}" (already cached).`);
      return;
    }
    if (entry.type === 'image') {
      this.scene.load.image(entry.key, entry.path);
    } else {
      this.scene.load.audio(entry.key, entry.path);
    }
  }

  /**
   * Retry failed loads (with cache-busting) outside preload; call from the
   * host scene's create(). Returns keys that still need placeholder fallback.
   */
  retryFailed(): string[] {
    const toRetry: ManifestEntry[] = [];
    for (const [key, retries] of this.failed) {
      if (retries <= MAX_RETRIES) {
        const entry = ASSET_MANIFEST.find((e) => e.key === key);
        if (entry) toRetry.push(entry);
      }
    }
    if (toRetry.length === 0) return [];

    this.queued = true;
    this.scene.load.once('complete', () => {
      this.queued = false;
      this.applyPlaceholders();
    });
    for (const entry of toRetry) {
      const bust = entry.path + (entry.path.includes('?') ? '&' : '?') + 'r=' + (this.failed.get(entry.key) ?? 1);
      if (entry.type === 'image') {
        this.scene.load.image(entry.key, bust);
      } else {
        this.scene.load.audio(entry.key, bust);
      }
    }
    this.scene.load.start();
    return toRetry.map((e) => e.key);
  }

  /** Final safety net: placeholder textures for anything still missing. */
  applyPlaceholders(): number {
    const stillFailed = Array.from(this.failed.keys()).filter((key) => {
      const entry = ASSET_MANIFEST.find((e) => e.key === key);
      return !!entry && entry.type === 'image' && !this.scene.textures.exists(key);
    });
    let created = 0;
    for (const key of stillFailed) {
      const entry = ASSET_MANIFEST.find((e) => e.key === key);
      if (entry && PlaceholderFactory.createPlaceholder(this.scene, entry)) created++;
    }
    return created;
  }

  get isRetrying(): boolean {
    return this.queued;
  }

  get failedKeys(): string[] {
    return Array.from(this.failed.keys());
  }
}