import Phaser from 'phaser';
import {
  ASSET_CATALOG,
  CatalogEntry,
  OVERSIZE_WARNING_BYTES,
  isCatalogKey,
} from './catalog';

export interface LoaderWarning {
  key: string;
  message: string;
}

export interface LoaderReport {
  loadedImages: string[];
  loadedAudio: string[];
  warnings: LoaderWarning[];
  failed: string[];
}

export type LoadErrorHandlerFn = (key: string, path: string) => void;

/**
 * AssetLoader — preloads and validates every catalog entry for the boot and
 * gameplay scenes.
 *
 * - Rejects duplicate keys before any load begins.
 * - Warns (does not fail) on oversized assets.
 * - Routes every missing asset to the core error handler callback instead of
 *   letting Phaser silently swallow the failure.
 */
export class AssetLoader {
  private scene: Phaser.Scene;
  private onError: LoadErrorHandlerFn | null;
  private warnings: LoaderWarning[] = [];
  private failed: string[] = [];
  private loadedImages: string[] = [];
  private loadedAudio: string[] = [];
  private queued = false;

  constructor(scene: Phaser.Scene, onError?: LoadErrorHandlerFn) {
    this.scene = scene;
    this.onError = onError ?? null;
  }

  /** Queue every catalog asset into the scene's Phaser loader. */
  preloadAll(): void {
    if (this.queued) return;
    this.queued = true;

    const seen = new Set<string>();
    for (const entry of ASSET_CATALOG) {
      if (seen.has(entry.key)) {
        // Defensive: catalog itself already rejects duplicates at module load,
        // but a hand-edited catalog array must still be caught here.
        this.fail(entry.key, entry.path, 'duplicate asset key rejected');
        continue;
      }
      seen.add(entry.key);

      if (entry.approxBytes > OVERSIZE_WARNING_BYTES) {
        this.warnings.push({
          key: entry.key,
          message: `oversized asset (~${Math.round(entry.approxBytes / 1024)} KB) may slow the boot load`,
        });
      }

      if (entry.kind === 'image') {
        this.scene.load.image(entry.key, entry.path);
      } else {
        this.scene.load.audio(entry.key, entry.path);
      }
    }

    this.scene.load.on(Phaser.Loader.Events.FILE_LOAD_ERROR, (file: any) => {
      this.fail(file.key, file.src, 'file failed to load');
    });
  }

  /** Called from the scene's create() after the load completes. */
  validateLoaded(): LoaderReport {
    const tex = this.scene.textures;
    const audioCache = this.scene.cache.audio;

    for (const entry of ASSET_CATALOG) {
      if (this.failed.includes(entry.key)) continue;
      if (entry.kind === 'image') {
        if (tex.exists(entry.key)) {
          this.loadedImages.push(entry.key);
        } else {
          this.fail(entry.key, entry.path, 'texture missing after load');
        }
      } else if (audioCache.exists(entry.key)) {
        this.loadedAudio.push(entry.key);
      } else {
        this.fail(entry.key, entry.path, 'audio missing after load');
      }
    }
    return this.report();
  }

  /** Resolve a texture key, falling back to a catalog key if missing. */
  resolveTexture(key: string, fallbackKey: string): string {
    if (this.scene.textures.exists(key)) return key;
    if (isCatalogKey(fallbackKey) && this.scene.textures.exists(fallbackKey)) {
      this.warnings.push({ key, message: `texture '${key}' missing; using '${fallbackKey}'` });
      return fallbackKey;
    }
    this.fail(key, '', 'no texture and no catalog fallback');
    return fallbackKey;
  }

  private fail(key: string, path: string, reason: string): void {
    if (!this.failed.includes(key)) this.failed.push(key);
    if (this.onError) {
      this.onError(key, path);
    } else {
      // Core error handler contract: never a silent crash.
      throw new Error(`[asset_pipeline] asset '${key}' (${path}) failed: ${reason}`);
    }
  }

  report(): LoaderReport {
    return {
      loadedImages: [...this.loadedImages],
      loadedAudio: [...this.loadedAudio],
      warnings: [...this.warnings],
      failed: [...this.failed],
    };
  }
}

/** Convenience: build a full preload + validate flow for a boot scene. */
export function preloadCatalog(
  scene: Phaser.Scene,
  onError?: LoadErrorHandlerFn
): AssetLoader {
  const loader = new AssetLoader(scene, onError);
  loader.preloadAll();
  return loader;
}

export type { CatalogEntry };