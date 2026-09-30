import Phaser from 'phaser';
import { FALLBACK_TEXTURE_KEY } from './keys';

/**
 * PlaceholderFactory: last-resort procedural texture generation.
 *
 * NOTE: this exists ONLY as the load-failure fallback required by the asset
 * pipeline spec. Catalog textures are always preferred; a placeholder is
 * generated solely when a real asset 404s so the game still boots.
 */
export class PlaceholderFactory {
  private scene: Phaser.Scene;
  private generated = new Set<string>();

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  /** Ensure the generic fallback texture exists (small neutral square). */
  ensureFallback(): string {
    return this.ensure(FALLBACK_TEXTURE_KEY, 32, 32, 0x8888aa, 0x444466);
  }

  /**
   * Generate (once) a placeholder texture for `key` if the real asset failed.
   * Returns the key under which a usable texture now exists.
   */
  ensure(key: string, width = 32, height = 32, fill = 0x9944ff, stroke = 0x221133): string {
    if (this.scene.textures.exists(key)) return key;
    const cacheKey = `${key}:${width}x${height}`;
    if (this.generated.has(cacheKey)) return key;

    const w = Math.max(4, Math.floor(width));
    const h = Math.max(4, Math.floor(height));
    const g = this.scene.make.graphics({ x: 0, y: 0 }, false);
    g.fillStyle(fill, 1);
    g.fillRect(0, 0, w, h);
    g.lineStyle(2, stroke, 1);
    g.strokeRect(1, 1, w - 2, h - 2);
    // diagonal marker so placeholders are visually obvious in QA
    g.lineStyle(2, stroke, 0.6);
    g.beginPath();
    g.moveTo(0, 0);
    g.lineTo(w, h);
    g.strokePath();
    g.generateTexture(key, w, h);
    g.destroy();
    this.generated.add(cacheKey);
    return key;
  }

  /** Placeholder dimensions per entity, so fallbacks roughly match real art. */
  static sizeHint(key: string): { width: number; height: number } {
    const hints: Record<string, [number, number]> = {
      player_ship: [99, 75],
      player_ship_damaged: [99, 76],
      player_shield: [133, 108],
      thruster: [16, 40],
      powerup_bolt: [34, 33],
      powerup_shield: [34, 33],
      powerup_star: [31, 30],
      enemy_fighter: [93, 84],
      enemy_scout: [104, 84],
      enemy_heavy: [82, 84],
      enemy_ufo: [91, 91],
      laser_player: [9, 54],
      laser_enemy: [9, 54],
      laser_hit: [48, 46],
      meteor_big: [101, 84],
      meteor_med: [43, 43],
      meteor_small: [28, 28],
      background: [256, 256],
      background_alt: [256, 256],
      star_particle: [25, 24],
      explosion: [14, 31],
      hud_life: [33, 26],
      hint_runner_bug: [64, 64],
      hint_tank_bug: [64, 64],
    };
    const hint = hints[key];
    return hint ? { width: hint[0], height: hint[1] } : { width: 32, height: 32 };
  }
}