import Phaser from 'phaser';
import {
  ASSET_PATHS,
  AUDIO_KEYS,
  FALLBACK_TEXTURE_KEY,
  TEXTURE_KEYS,
  isDuplicateKey,
  resolveTextureKey,
} from './keys';
import { PlaceholderFactory } from './placeholder_factory';

export interface LoadProgress {
  loaded: number;
  total: number;
  ratio: number;
}

export type ProgressCallback = (p: LoadProgress) => void;

/**
 * AssetLoader: loads every catalog texture and audio clip once, under its
 * entity id as the key. Per-asset failures log a warning and substitute a
 * procedurally generated placeholder so the game always runs.
 */
export class AssetLoader {
  private scene: Phaser.Scene;
  private placeholders: PlaceholderFactory;
  private seenKeys = new Set<string>();
  private failed = new Set<string>();
  private loadedCount = 0;
  private totalCount = 0;
  private onProgress: ProgressCallback | null = null;

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
    this.placeholders = new PlaceholderFactory(scene);
  }

  /** Queue every catalog asset. Call from the Boot scene's preload(). */
  loadAll(onProgress?: ProgressCallback): void {
    this.onProgress = onProgress ?? null;
    this.totalCount = TEXTURE_KEYS.length + AUDIO_KEYS.length;

    for (const key of TEXTURE_KEYS) this.loadTexture(key);
    for (const key of AUDIO_KEYS) this.loadAudio(key);

    this.scene.load.on('filecomplete', this.handleFileComplete, this);
    this.scene.load.on('loaderror', this.handleLoadError, this);
    this.scene.load.once(Phaser.Loader.Events.COMPLETE, this.handleComplete, this);
  }

  /** Queue one texture, guarding against duplicate keys. */
  loadTexture(key: string): void {
    const path = ASSET_PATHS[key];
    if (!path) {
      console.warn(`[AssetLoader] no catalog path for key "${key}" — skipping`);
      return;
    }
    if (isDuplicateKey(this.seenKeys, key)) {
      console.warn(`[AssetLoader] duplicate key "${key}" ignored`);
      return;
    }
    this.seenKeys.add(key);
    this.scene.load.image(key, path);
  }

  /** Queue one audio clip, guarding against duplicate keys. */
  loadAudio(key: string): void {
    const path = ASSET_PATHS[key];
    if (!path) {
      console.warn(`[AssetLoader] no catalog path for audio "${key}" — skipping`);
      return;
    }
    if (isDuplicateKey(this.seenKeys, key)) {
      console.warn(`[AssetLoader] duplicate key "${key}" ignored`);
      return;
    }
    this.seenKeys.add(key);
    this.scene.load.audio(key, path);
  }

  /**
   * After the loader finishes: for every failed texture, generate a
   * placeholder under the SAME key so gameplay code can use keys unchanged.
   */
  finalize(): void {
    this.placeholders.ensureFallback();
    for (const key of TEXTURE_KEYS) {
      if (!this.scene.textures.exists(key)) {
        const size = PlaceholderFactory.sizeHint(key);
        this.placeholders.ensure(key, size.width, size.height);
        if (!this.failed.has(key)) this.failed.add(key);
      }
    }
    if (this.failed.size > 0) {
      console.warn(
        `[AssetLoader] substituted placeholders for: ${[...this.failed].join(', ')}`,
      );
    }
  }

  /**
   * Safe texture accessor: returns the requested key if the texture exists,
   * otherwise the fallback key. Never throws on unloaded textures.
   */
  texture(key: string): string {
    return resolveTextureKey(key, (k) => this.scene.textures.exists(k), FALLBACK_TEXTURE_KEY);
  }

  /** True when the audio clip loaded successfully. */
  hasAudio(key: string): boolean {
    return this.scene.sound.get(key) !== null || (this.scene.cache.audio && this.scene.cache.audio.exists(key));
  }

  /** Keys that failed and got placeholders (for diagnostics/HUD warnings). */
  failedKeys(): string[] {
    return [...this.failed];
  }

  private handleFileComplete(_fileKey: string): void {
    this.loadedCount = Math.min(this.loadedCount + 1, this.totalCount);
    this.emitProgress();
  }

  private handleLoadError(fileObj: Phaser.Loader.File): void {
    const key = fileObj && fileObj.key ? String(fileObj.key) : 'unknown';
    console.warn(`[AssetLoader] failed to load "${key}" (${fileObj.url}) — placeholder will be substituted`);
    this.failed.add(key);
    this.loadedCount = Math.min(this.loadedCount + 1, this.totalCount);
    this.emitProgress();
  }

  private handleComplete(): void {
    this.loadedCount = this.totalCount;
    this.emitProgress();
    this.finalize();
  }

  private emitProgress(): void {
    if (!this.onProgress) return;
    const total = Math.max(1, this.totalCount);
    this.onProgress({
      loaded: this.loadedCount,
      total: this.totalCount,
      ratio: Phaser.Math.Clamp(this.loadedCount / total, 0, 1),
    });
  }

  destroy(): void {
    this.scene.load.off('filecomplete', this.handleFileComplete, this);
    this.scene.load.off('loaderror', this.handleLoadError, this);
  }
}