import Phaser from 'phaser';
import { Gem } from './Gem';
import { SaveHandler, isValidGemId, type CollectibleSaveState } from './save_handler';
import rawConfig from './collectible_config.json';

export interface CollectibleConfig {
  version: number;
  gem: {
    textureKey: string;
    spinTextureKey: string;
    scale: number;
    bodyRadius: number;
    bodyOffset: number;
    bobDistance: number;
    bobDurationMs: number;
    bobStaggerMs: number;
    collectTween: { risePixels: number; durationMs: number; endScale: number };
  };
  score: { gemPoints: number; allGemsBonus: number };
  audio: { collectSfxKey: string; collectVolume: number };
  save: { storageKey: string; schemaVersion: number };
  idPrefix: string;
  maxIdLength: number;
}

export interface GemSpawnPoint {
  x: number;
  y: number;
  id?: string;
}

export interface CollectibleEvents {
  onCollect?: (info: { id: string; gemCount: number; total: number; score: number; points: number }) => void;
  onAllCollected?: (info: { gemCount: number; total: number; score: number }) => void;
}

// Owns all gems in a level: spawning, collection (with ID validation to
// prevent score manipulation), score tracking, persistence, and the
// all-gems-collected completion event that triggers the level win state.
export class CollectibleManager {
  readonly config: CollectibleConfig;
  readonly group: Phaser.Physics.Arcade.StaticGroup;
  readonly total: number;
  readonly saveHandler: SaveHandler;

  private gems = new Map<string, Gem>();
  private collectedIds = new Set<string>();
  private score = 0;
  private allCollectedFired = false;

  constructor(
    private scene: Phaser.Scene,
    spawnPoints: GemSpawnPoint[],
    private levelId: string,
    private events: CollectibleEvents = {}
  ) {
    this.config = rawConfig as CollectibleConfig;
    this.group = scene.physics.add.staticGroup();
    this.saveHandler = new SaveHandler(this.config);
    let index = 0;
    for (const p of spawnPoints) {
      const id = this.makeId(p.id, index);
      const gem = new Gem({ scene, x: p.x, y: p.y, id, config: this.config });
      this.group.add(gem.sprite);
      this.gems.set(id, gem);
      index++;
    }
    this.total = this.gems.size;
    this.restore();
  }

  private makeId(rawId: string | undefined, index: number): string {
    const candidate = rawId ?? `${this.config.idPrefix}${index}`;
    return isValidGemId(candidate, this.config) ? candidate : `${this.config.idPrefix}${index}`;
  }

  // Re-apply a previous session's collected gems (persistence).
  private restore(): void {
    const saved: CollectibleSaveState | null = this.saveHandler.load(this.levelId);
    if (!saved) return;
    for (const id of saved.collectedIds) {
      const gem = this.gems.get(id);
      if (gem && !gem.collected) {
        gem.collect();
        this.collectedIds.add(id);
      }
    }
    this.score = Math.min(saved.score, this.collectedIds.size * this.config.score.gemPoints);
    this.persist();
  }

  // Wire player overlap; call once after the player sprite exists.
  attach(player: Phaser.Physics.Arcade.Sprite): void {
    this.scene.physics.add.overlap(player, this.group, (_p, obj) => {
      const sprite = obj as Phaser.Physics.Arcade.Sprite;
      const gem = this.findBySprite(sprite);
      if (gem) this.collect(gem.id);
    });
  }

  private findBySprite(sprite: Phaser.Physics.Arcade.Sprite): Gem | undefined {
    for (const gem of this.gems.values()) {
      if (gem.sprite === sprite) return gem;
    }
    return undefined;
  }

  // Collect a gem by ID. IDs are validated against the spawn registry so
  // arbitrary/foreign IDs cannot inflate the score.
  collect(id: string): boolean {
    const gem = this.gems.get(id);
    if (!gem || gem.collected || this.collectedIds.has(id)) return false;
    const points = gem.collect();
    this.collectedIds.add(id);
    this.score += points;
    if (this.scene.sound && this.scene.cache.audio.exists(this.config.audio.collectSfxKey)) {
      this.scene.sound.play(this.config.audio.collectSfxKey, { volume: this.config.audio.collectVolume });
    }
    this.persist();
    this.events.onCollect?.({
      id,
      gemCount: this.collectedIds.size,
      total: this.total,
      score: this.score,
      points,
    });
    if (this.collectedIds.size >= this.total && this.total > 0 && !this.allCollectedFired) {
      this.allCollectedFired = true;
      this.score += this.config.score.allGemsBonus;
      this.persist();
      this.events.onAllCollected?.({
        gemCount: this.collectedIds.size,
        total: this.total,
        score: this.score,
      });
    }
    return true;
  }

  private persist(): void {
    this.saveHandler.save({
      schemaVersion: this.config.save.schemaVersion,
      levelId: this.levelId,
      collectedIds: [...this.collectedIds],
      score: this.score,
    });
  }

  get gemCount(): number {
    return this.collectedIds.size;
  }

  get currentScore(): number {
    return this.score;
  }

  get allCollected(): boolean {
    return this.total > 0 && this.collectedIds.size >= this.total;
  }

  // Reset for a fresh run (level restart).
  reset(): void {
    for (const gem of this.gems.values()) {
      if (gem.collected) {
        // Rebuild the gem in place so it can be collected again.
        const scene = this.scene;
        const sprite = gem.sprite;
        if (sprite.active) {
          scene.tweens.killTweensOf(sprite);
          sprite.destroy();
        }
      }
    }
    this.gems.clear();
    this.collectedIds.clear();
    this.score = 0;
    this.allCollectedFired = false;
    this.saveHandler.clear(this.levelId);
  }

  destroy(): void {
    for (const gem of this.gems.values()) gem.destroy();
    this.gems.clear();
  }
}