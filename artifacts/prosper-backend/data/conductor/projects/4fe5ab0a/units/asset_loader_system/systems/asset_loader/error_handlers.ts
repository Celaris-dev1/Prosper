import Phaser from 'phaser';
import { ASSET_KEYS } from './constants.js';

/**
 * Logs a warning when an asset fails to load.
 */
export function handleLoadError(key: string, error: any): void {
  console.warn(`Asset load error for "${key}":`, error);
}

/**
 * Generates a simple placeholder texture for a missing asset.
 * The placeholder is a magenta square (32x32).
 */
export function createPlaceholder(scene: Phaser.Scene, key: string): void {
  const size = 32;
  const graphics = scene.add.graphics();
  graphics.fillStyle(0xff00ff, 1);
  graphics.fillRect(0, 0, size, size);
  graphics.generateTexture(key, size, size);
  graphics.destroy();
}