import Phaser from 'phaser';
import type { ManifestEntry } from './AssetManifest';

const PLACEHOLDER_COLORS: Record<string, number> = {
  card: 0x4a5a7a,
  background: 0x3a2a2a,
  chip: 0x7a4a4a,
  die: 0x7a2a2a,
  hint: 0x2a3a4a,
};

function colorFor(entry: ManifestEntry): number {
  if (entry.key.startsWith('card_')) return PLACEHOLDER_COLORS.card;
  if (entry.key.startsWith('background') || entry.key.startsWith('reward_card')) return PLACEHOLDER_COLORS.background;
  if (entry.key.startsWith('player_')) return PLACEHOLDER_COLORS.chip;
  if (entry.key.startsWith('enemy_') || entry.key.startsWith('intent_')) return PLACEHOLDER_COLORS.die;
  return PLACEHOLDER_COLORS.hint;
}

/**
 * Procedurally generates a fallback texture under the SAME key a failed
 * asset would have used, so gameplay code can reference keys unconditionally.
 */
export class PlaceholderFactory {
  /** Returns true if a placeholder was created, false if one already existed. */
  static createPlaceholder(scene: Phaser.Scene, entry: ManifestEntry): boolean {
    if (entry.type !== 'image') {
      console.warn(`[PlaceholderFactory] audio asset "${entry.key}" failed; no placeholder possible (skipping gracefully).`);
      return false;
    }
    if (scene.textures.exists(entry.key)) {
      return false; // double-create prevention
    }
    const w = entry.width ?? 64;
    const h = entry.height ?? 64;
    const g = scene.make.graphics({ x: 0, y: 0 }, false);
    const fill = colorFor(entry);
    g.fillStyle(fill, 1);
    g.fillRect(0, 0, w, h);
    g.lineStyle(2, 0xffffff, 0.8);
    g.strokeRect(1, 1, w - 2, h - 2);
    g.lineStyle(1, 0x000000, 0.4);
    for (let y = 8; y < h; y += 8) {
      g.beginPath();
      g.moveTo(4, y);
      g.lineTo(w - 4, y);
      g.strokePath();
    }
    g.generateTexture(entry.key, w, h);
    g.destroy();
    console.warn(`[PlaceholderFactory] generated placeholder texture for "${entry.key}" (${w}x${h}).`);
    return true;
  }

  /** Ensures every image key in the manifest has SOME texture available. */
  static ensureAllPlaceholders(scene: Phaser.Scene, entries: ManifestEntry[]): number {
    let created = 0;
    for (const entry of entries) {
      if (entry.type === 'image' && !scene.textures.exists(entry.key)) {
        if (this.createPlaceholder(scene, entry)) created++;
      }
    }
    return created;
  }
}