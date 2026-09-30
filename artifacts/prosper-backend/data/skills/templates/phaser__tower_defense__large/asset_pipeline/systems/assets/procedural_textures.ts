import Phaser from 'phaser';
import { isCatalogKey } from './catalog';

/**
 * ProceduralTextures — caches GENERATED-ONLY textures for effects that have
 * NO catalog sprite (tower range circles, build-spot highlight rings, and
 * soft glow halos). Everything that HAS a catalog key (enemies, projectiles,
 * tiles, turrets) is loaded from real files by the loader and must never be
 * re-created here.
 *
 * Every generated texture is cached in the scene's TextureManager, so each
 * unique (kind, radius, color) combination is drawn exactly once per session.
 */

export interface RingOptions {
  radius: number;
  color: number;
  alpha?: number;
  thickness?: number;
}

const RANGE_PREFIX = 'proc_range_';
const RING_PREFIX = 'proc_ring_';
const GLOW_PREFIX = 'proc_glow_';

export class ProceduralTextures {
  private scene: Phaser.Scene;
  /** Memo of key -> true for textures we generated this session. */
  private generated = new Set<string>();

  constructor(scene: Phaser.Scene) {
    this.scene = scene;
  }

  /** Guard: refuse to procedurally generate anything the catalog provides. */
  private assertNotCatalog(key: string): void {
    if (isCatalogKey(key)) {
      throw new Error(
        `[procedural_textures] refusing to generate '${key}': a real catalog file exists for it`
      );
    }
  }

  private ensure(key: string, width: number, height: number, draw: (g: Phaser.GameObjects.Graphics) => void): string {
    if (this.scene.textures.exists(key)) {
      this.generated.add(key);
      return key;
    }
    this.assertNotCatalog(key);
    const g = this.scene.make.graphics({ x: 0, y: 0 }, false);
    draw(g);
    g.generateTexture(key, width, height);
    g.destroy();
    this.generated.add(key);
    return key;
  }

  /**
   * Filled translucent circle showing a tower's attack range.
   * No catalog sprite exists for range indicators, so generation is correct.
   */
  rangeCircle(radius: number, color = 0x7fd8ff, alpha = 0.18): string {
    const size = Math.ceil(radius * 2) + 4;
    const key = `${RANGE_PREFIX}${radius}_${color.toString(16)}`;
    return this.ensure(key, size, size, (g) => {
      g.fillStyle(color, alpha);
      g.fillCircle(size / 2, size / 2, radius);
      g.lineStyle(2, color, 0.8);
      g.strokeCircle(size / 2, size / 2, radius);
    });
  }

  /** Thin outline ring highlighting a selected build spot. */
  highlightRing(radius: number, color = 0xffe47a, thickness = 3): string {
    const size = Math.ceil(radius * 2) + 4;
    const key = `${RING_PREFIX}${radius}_${color.toString(16)}`;
    return this.ensure(key, size, size, (g) => {
      g.lineStyle(thickness, color, 0.9);
      g.strokeCircle(size / 2, size / 2, radius);
    });
  }

  /** Soft radial glow used behind explosion/fire catalog sprites. */
  glow(radius: number, color = 0xffaa33, alpha = 0.35): string {
    const size = Math.ceil(radius * 2) + 4;
    const key = `${GLOW_PREFIX}${radius}_${color.toString(16)}`;
    return this.ensure(key, size, size, (g) => {
      for (let i = 3; i >= 1; i--) {
        g.fillStyle(color, (alpha / 3) * (4 - i));
        g.fillCircle(size / 2, size / 2, (radius * i) / 3);
      }
    });
  }

  /** True if this cache generated the given key this session. */
  hasGenerated(key: string): boolean {
    return this.generated.has(key);
  }

  /** Number of textures generated (for tests / diagnostics). */
  generatedCount(): number {
    return this.generated.size;
  }

  /** Clear memo only; the TextureManager keeps ownership of the textures. */
  reset(): void {
    this.generated.clear();
  }
}