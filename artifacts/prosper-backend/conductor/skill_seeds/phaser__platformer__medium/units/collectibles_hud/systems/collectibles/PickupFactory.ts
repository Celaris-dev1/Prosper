import type { CollectibleKind } from './ProgressState.js';

export interface PickupDefinition {
  id: string;
  kind: CollectibleKind;
  x: number;
  y: number;
  textureKey?: string;
  scoreValue?: number;
}

interface PickupSpriteLike {
  setData?(key: string, value: unknown): this;
  setDepth?(depth: number): this;
  setOrigin?(x: number, y?: number): this;
  setScale?(scale: number): this;
  setImmovable?(value: boolean): this;
  body?: { setAllowGravity?(value: boolean): void };
}

interface PickupSceneLike {
  physics?: {
    add?: {
      image?: (x: number, y: number, texture: string) => PickupSpriteLike;
    };
  };
  textures?: { exists?: (key: string) => boolean };
}

const DEFAULT_TEXTURE: Record<CollectibleKind, string> = {
  crystal: 'coin',
  heart: 'hud_heart',
};

const ALLOWED_TEXTURES = new Set(['coin', 'coin_side', 'hud_heart', 'hud_heart_empty']);

export class PickupFactory {
  constructor(private readonly scene: PickupSceneLike) {}

  create(definition: unknown): PickupSpriteLike | null {
    if (!PickupFactory.isValidDefinition(definition)) return null;
    const pickup = definition as PickupDefinition;
    const texture = pickup.textureKey ?? DEFAULT_TEXTURE[pickup.kind];
    if (!ALLOWED_TEXTURES.has(texture)) return null;
    if (this.scene.textures?.exists && !this.scene.textures.exists(texture)) return null;

    const createPhysicsImage = this.scene.physics?.add?.image;
    if (typeof createPhysicsImage !== 'function') return null;

    try {
      const sprite = createPhysicsImage.call(this.scene.physics?.add, pickup.x, pickup.y, texture);
      sprite.setData?.('collectible', true);
      sprite.setData?.('collectibleId', pickup.id);
      sprite.setData?.('collectibleKind', pickup.kind);
      sprite.setData?.('scoreValue', pickup.scoreValue ?? 10);
      sprite.setDepth?.(5);
      sprite.setImmovable?.(true);
      sprite.body?.setAllowGravity?.(false);
      return sprite;
    } catch {
      return null;
    }
  }

  static isValidDefinition(value: unknown): value is PickupDefinition {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return false;
    const item = value as Partial<PickupDefinition>;
    return typeof item.id === 'string' && item.id.trim().length > 0 && item.id.length <= 160 &&
      (item.kind === 'crystal' || item.kind === 'heart') &&
      typeof item.x === 'number' && Number.isFinite(item.x) &&
      typeof item.y === 'number' && Number.isFinite(item.y) &&
      (item.textureKey === undefined || (typeof item.textureKey === 'string' && ALLOWED_TEXTURES.has(item.textureKey))) &&
      (item.scoreValue === undefined || (typeof item.scoreValue === 'number' && Number.isFinite(item.scoreValue) && item.scoreValue >= 0));
  }
}