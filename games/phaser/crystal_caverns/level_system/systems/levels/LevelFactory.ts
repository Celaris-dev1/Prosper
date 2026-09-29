import { validateLevel, type LevelDefinition, type PlatformDefinition, type TilePoint } from './levelData.js';
import { PlatformHazards, type MovingPlatformRuntime } from './PlatformHazards.js';

type SpriteLike = {
  x: number;
  y: number;
  body?: { setSize?(width: number, height: number): unknown; setOffset?(x: number, y: number): unknown; [key: string]: unknown };
  setDepth?(depth: number): unknown;
  setOrigin?(x: number, y?: number): unknown;
  setPosition?(x: number, y: number): unknown;
  setImmovable?(value: boolean): unknown;
  refreshBody?(): unknown;
};

type GroupLike = {
  create(x: number, y: number, texture: string): SpriteLike;
  add?(child: unknown): unknown;
};

export interface BuiltLevel {
  definition: LevelDefinition;
  worldWidth: number;
  worldHeight: number;
  spawn: { x: number; y: number };
  solids: GroupLike;
  platforms: GroupLike;
  spikes: GroupLike;
  checkpointTrigger: unknown;
  goalTrigger: unknown;
  movingPlatforms: MovingPlatformRuntime[];
  errorState: null | { message: string; cause?: unknown };
}

type SceneLike = {
  physics: {
    add: {
      staticGroup(): GroupLike;
      group?(config?: Record<string, unknown>): GroupLike;
      existing?(object: unknown, isStatic?: boolean): unknown;
    };
  };
  add: { zone(x: number, y: number, width: number, height: number): { x: number; y: number; setOrigin?(x: number, y?: number): unknown } };
  textures?: { exists?(key: string): boolean };
};

const TILE_SIZE = 64;
const requiredTextures = ['ground_top', 'ground_fill', 'platform_left', 'platform_mid', 'platform_right', 'spikes', 'flag_a'];

function center(point: TilePoint): { x: number; y: number } {
  return { x: (point.col + 0.5) * TILE_SIZE, y: (point.row + 0.5) * TILE_SIZE };
}

function requireTextures(scene: SceneLike): void {
  if (!scene.textures?.exists) return;
  const missing = requiredTextures.filter((key) => !scene.textures?.exists?.(key));
  if (missing.length) throw new Error(`Missing level textures: ${missing.join(', ')}`);
}

function setDepth(sprite: SpriteLike, depth: number): void {
  sprite.setDepth?.(depth);
  sprite.setOrigin?.(0.5, 0.5);
}

function buildPlatformTiles(group: GroupLike, platform: PlatformDefinition): SpriteLike[] {
  const tiles: SpriteLike[] = [];
  for (let index = 0; index < platform.length; index += 1) {
    const texture = platform.length === 1 ? 'platform_mid'
      : index === 0 ? 'platform_left'
      : index === platform.length - 1 ? 'platform_right'
      : 'platform_mid';
    const point = { col: platform.col + index, row: platform.row };
    const position = center(point);
    const tile = group.create(position.x, position.y, texture);
    setDepth(tile, 10);
    tile.body?.setSize?.(TILE_SIZE, TILE_SIZE * 0.45);
    tile.body?.setOffset?.(0, 0);
    tiles.push(tile);
  }
  return tiles;
}

function createTrigger(scene: SceneLike, point: TilePoint, width: number, height: number): unknown {
  const position = center(point);
  const zone = scene.add.zone(position.x, position.y - height / 2, width, height);
  zone.setOrigin?.(0.5, 0);
  scene.physics.add.existing?.(zone, true);
  return zone;
}

export class LevelFactory {
  private readonly hazards: PlatformHazards;

  constructor(tileSize = TILE_SIZE) {
    this.hazards = new PlatformHazards(tileSize);
  }

  build(scene: SceneLike, definition: LevelDefinition): BuiltLevel {
    try {
      validateLevel(definition);
      requireTextures(scene);

      const solids = scene.physics.add.staticGroup();
      const platforms = scene.physics.add.staticGroup();
      const spikes = scene.physics.add.staticGroup();
      const movingPlatforms: MovingPlatformRuntime[] = [];

      for (const span of definition.ground) {
        for (let col = span.from; col < span.to; col += 1) {
          const top = solids.create((col + 0.5) * TILE_SIZE, (definition.groundRow + 0.5) * TILE_SIZE, 'ground_top');
          setDepth(top, 5);
          for (let row = definition.groundRow + 1; row < definition.heightTiles; row += 1) {
            const fill = solids.create((col + 0.5) * TILE_SIZE, (row + 0.5) * TILE_SIZE, 'ground_fill');
            setDepth(fill, 5);
          }
        }
      }

      for (const platform of definition.platforms) {
        const targetGroup = platform.path && scene.physics.add.group
          ? scene.physics.add.group({ allowGravity: false, immovable: true })
          : platforms;
        const tiles = buildPlatformTiles(targetGroup, platform);
        if (platform.path) {
          const pathStart = center(platform.path[0]);
          const sprite = tiles[0];
          sprite.setImmovable?.(true);
          movingPlatforms.push({
            sprite: {
              x: pathStart.x + ((platform.length - 1) * TILE_SIZE) / 2,
              y: pathStart.y,
              setPosition: (x: number, y: number) => {
                const dx = x - sprite.x;
                const dy = y - sprite.y;
                sprite.setPosition?.(x, y);
                for (const tile of tiles.slice(1)) tile.setPosition?.(tile.x + dx, tile.y + dy);
              },
            },
            definition: platform,
            segment: 0,
            segmentProgress: 0,
            direction: 1,
          });
          const initialX = pathStart.x + ((platform.length - 1) * TILE_SIZE) / 2;
          const initialY = pathStart.y;
          const offsetX = initialX - center({ col: platform.col, row: platform.row }).x;
          const offsetY = initialY - center({ col: platform.col, row: platform.row }).y;
          tiles.forEach((tile, index) => tile.setPosition?.(
            initialX + (index - (platform.length - 1) / 2) * TILE_SIZE,
            initialY + offsetY,
          ));
          if (offsetX !== 0) {
            const adjusted = initialX;
            movingPlatforms[movingPlatforms.length - 1].sprite.x = adjusted;
          }
        }
      }

      for (const point of definition.spikes) {
        const position = center(point);
        const spike = spikes.create(position.x, position.y, 'spikes');
        setDepth(spike, 12);
        spike.body?.setSize?.(TILE_SIZE * 0.8, TILE_SIZE * 0.4);
        spike.body?.setOffset?.(TILE_SIZE * 0.1, TILE_SIZE * 0.6);
      }

      const checkpointTrigger = createTrigger(scene, definition.checkpoint, TILE_SIZE * 0.7, TILE_SIZE * 2);
      const goalTrigger = createTrigger(scene, definition.goal, TILE_SIZE, (definition.goal.row + 1) * TILE_SIZE);

      return {
        definition,
        worldWidth: definition.widthTiles * TILE_SIZE,
        worldHeight: definition.heightTiles * TILE_SIZE,
        spawn: center(definition.playerStart),
        solids,
        platforms,
        spikes,
        checkpointTrigger,
        goalTrigger,
        movingPlatforms,
        errorState: null,
      };
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Level could not be built.';
      return {
        definition,
        worldWidth: Math.max(0, (definition?.widthTiles ?? 0) * TILE_SIZE),
        worldHeight: Math.max(0, (definition?.heightTiles ?? 0) * TILE_SIZE),
        spawn: { x: 0, y: 0 },
        solids: { create: () => { throw new Error(message); } },
        platforms: { create: () => { throw new Error(message); } },
        spikes: { create: () => { throw new Error(message); } },
        checkpointTrigger: null,
        goalTrigger: null,
        movingPlatforms: [],
        errorState: { message, cause },
      };
    }
  }

  update(level: BuiltLevel, deltaMs: number): void {
    if (level.errorState) return;
    this.hazards.updateMovingPlatforms(level.movingPlatforms, deltaMs);
  }

  clampActor(actor: Parameters<PlatformHazards['clampActor']>[0], level: BuiltLevel): boolean {
    return this.hazards.clampActor(actor, level.worldWidth);
  }

  isOutOfBounds(actor: Parameters<PlatformHazards['isOutOfBounds']>[0], level: BuiltLevel): boolean {
    return this.hazards.isOutOfBounds(actor, level.worldHeight);
  }
}