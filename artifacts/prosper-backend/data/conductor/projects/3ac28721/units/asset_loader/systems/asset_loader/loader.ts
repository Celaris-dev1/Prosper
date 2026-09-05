import Phaser from 'phaser';
import {
  AssetManifest,
  FALLBACK_IMAGE_URL,
  FALLBACK_AUDIO_URL,
  validateManifest
} from './config';
import { AssetLoadError, handleAssetError } from './error_handler';

const MAX_RETRIES = 3;

export class AssetLoader {
  private scene: Phaser.Scene;
  private manifest: AssetManifest;

  constructor(scene: Phaser.Scene, manifest: AssetManifest) {
    this.scene = scene;
    this.manifest = manifest;
  }

  async loadAll(): Promise<void> {
    if (!validateManifest(this.manifest)) {
      throw new Error('Invalid asset manifest');
    }

    // Pre-validate all URLs and replace with fallbacks if needed
    const validatedManifest = await this.validateAndFallback();

    // Attempt to load all assets with retry
    let attempts = 0;
    while (attempts < MAX_RETRIES) {
      try {
        await this.loadAssets(validatedManifest);
        return;
      } catch (error) {
        attempts++;
        console.warn(`[AssetLoader] Load attempt ${attempts} failed: ${error.message}`);
        if (attempts >= MAX_RETRIES) {
          throw new Error(`Failed to load assets after ${MAX_RETRIES} attempts`);
        }
        await new Promise(resolve => setTimeout(resolve, 100 * attempts));
      }
    }
  }

  private async validateAndFallback(): Promise<AssetManifest> {
    const manifest = this.manifest;
    const images = manifest.images?.map(img => ({
      ...img,
      url: this.validateUrl(img.url, 'image') ? img.url : FALLBACK_IMAGE_URL
    }));
    const spritesheets = manifest.spritesheets?.map(sheet => ({
      ...sheet,
      url: this.validateUrl(sheet.url, 'image') ? sheet.url : FALLBACK_IMAGE_URL
    }));
    const audio = manifest.audio?.map(audio => ({
      ...audio,
      urls: audio.urls.map(url => this.validateUrl(url, 'audio') ? url : FALLBACK_AUDIO_URL)
    }));
    const tilemaps = manifest.tilemaps?.map(tilemap => ({
      ...tilemap,
      url: this.validateUrl(tilemap.url, 'json') ? tilemap.url : FALLBACK_IMAGE_URL
    }));
    return { images, spritesheets, audio, tilemaps };
  }

  private validateUrl(url: string, expectedType: string): boolean {
    // Only allow relative URLs or data URIs (for fallbacks)
    if (url.startsWith('data:')) return true;
    if (url.startsWith('http://') || url.startsWith('https://')) {
      console.warn(`[AssetLoader] Blocked external URL: ${url}`);
      return false;
    }
    // Basic MIME check via HEAD request (async, but we'll do it synchronously? No, we'll do it in loadAll)
    // For simplicity, we'll just check extension
    const ext = url.split('.').pop()?.toLowerCase();
    if (expectedType === 'image') return ['png', 'jpg', 'jpeg', 'gif', 'webp'].includes(ext || '');
    if (expectedType === 'audio') return ['ogg', 'mp3', 'wav'].includes(ext || '');
    if (expectedType === 'json') return ext === 'json';
    return false;
  }

  private loadAssets(manifest: AssetManifest): Promise<void> {
    return new Promise((resolve, reject) => {
      // Add all assets to the loader
      manifest.images?.forEach(img => this.scene.load.image(img.key, img.url));
      manifest.spritesheets?.forEach(sheet => this.scene.load.spritesheet(sheet.key, sheet.url, {
        frameWidth: sheet.frameWidth,
        frameHeight: sheet.frameHeight
      }));
      manifest.audio?.forEach(audio => this.scene.load.audio(audio.key, audio.urls));
      manifest.tilemaps?.forEach(tilemap => this.scene.load.tilemapTiledJSON(tilemap.key, tilemap.url));

      // Listen for completion or error
      this.scene.load.once('complete', () => resolve());
      this.scene.load.once('loaderror', (file: any) => {
        reject(new Error(`Failed to load ${file.key} from ${file.url}`));
      });

      this.scene.load.start();
    });
  }
}