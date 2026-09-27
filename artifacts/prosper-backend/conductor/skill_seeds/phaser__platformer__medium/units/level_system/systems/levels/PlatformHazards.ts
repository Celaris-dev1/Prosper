import type { PlatformDefinition, TilePoint } from './levelData.js';

export interface MovingPlatformLike {
  x: number;
  y: number;
  setPosition(x: number, y: number): unknown;
}

export interface MovingPlatformRuntime {
  sprite: MovingPlatformLike;
  definition: PlatformDefinition;
  segment: number;
  segmentProgress: number;
  direction: 1 | -1;
}

export interface BoundsBodyLike {
  x: number;
  y: number;
  width: number;
  height: number;
  prev?: { x: number; y: number };
}

export interface BoundedActorLike {
  x: number;
  y: number;
  body?: BoundsBodyLike;
  setPosition?(x: number, y: number): unknown;
  setVelocity?(x: number, y: number): unknown;
}

export class PlatformHazards {
  private readonly tileSize: number;

  constructor(tileSize = 64) {
    if (!Number.isFinite(tileSize) || tileSize <= 0) throw new Error('tileSize must be a positive number.');
    this.tileSize = tileSize;
  }

  updateMovingPlatforms(platforms: MovingPlatformRuntime[], deltaMs: number): void {
    if (!Number.isFinite(deltaMs) || deltaMs < 0) return;
    const elapsedSeconds = Math.min(deltaMs, 100) / 1000;

    for (const runtime of platforms) {
      const path = runtime.definition.path;
      if (!path || path.length < 2) continue;
      const from = path[runtime.segment];
      const nextIndex = runtime.segment + runtime.direction;
      const to = path[nextIndex];
      if (!from || !to) {
        runtime.direction = runtime.direction === 1 ? -1 : 1;
        runtime.segment = Math.max(0, Math.min(path.length - 1, runtime.segment));
        continue;
      }

      const startX = (from.col + runtime.definition.length / 2) * this.tileSize;
      const endX = (to.col + runtime.definition.length / 2) * this.tileSize;
      const startY = (from.row + 0.5) * this.tileSize;
      const endY = (to.row + 0.5) * this.tileSize;
      const distance = Math.hypot(endX - startX, endY - startY);
      const speed = runtime.definition.speed ?? 0;
      if (!Number.isFinite(speed) || speed <= 0 || distance <= 0) continue;

      runtime.segmentProgress += (speed * elapsedSeconds) / distance;
      while (runtime.segmentProgress >= 1) {
        runtime.segmentProgress -= 1;
        runtime.segment += runtime.direction;
        if (runtime.segment >= path.length - 1) {
          runtime.segment = path.length - 1;
          runtime.direction = -1;
        } else if (runtime.segment <= 0) {
          runtime.segment = 0;
          runtime.direction = 1;
        }
      }

      const segmentStart = path[runtime.segment];
      const segmentEnd = path[runtime.segment + runtime.direction];
      if (!segmentStart || !segmentEnd) continue;
      const t = Math.max(0, Math.min(1, runtime.segmentProgress));
      const x = (segmentStart.col + runtime.definition.length / 2) * this.tileSize +
        ((segmentEnd.col - segmentStart.col) * this.tileSize * t);
      const y = (segmentStart.row + 0.5) * this.tileSize +
        ((segmentEnd.row - segmentStart.row) * this.tileSize * t);
      runtime.sprite.setPosition(x, y);
    }
  }

  clampActor(actor: BoundedActorLike, worldWidth: number): boolean {
    if (!Number.isFinite(worldWidth) || worldWidth <= 0) return false;
    const body = actor.body;
    const halfWidth = body ? body.width / 2 : 0;
    const minX = halfWidth;
    const maxX = Math.max(minX, worldWidth - halfWidth);
    const clampedX = Math.max(minX, Math.min(maxX, actor.x));
    if (clampedX === actor.x) return false;
    actor.setPosition?.(clampedX, actor.y);
    if (body) body.x = clampedX - halfWidth;
    if (body?.prev) body.prev.x = body.x;
    return true;
  }

  isOutOfBounds(actor: BoundedActorLike, worldHeight: number, margin = this.tileSize): boolean {
    if (!Number.isFinite(worldHeight) || worldHeight <= 0) return false;
    const top = actor.body?.y ?? actor.y;
    return top > worldHeight + Math.max(0, margin);
  }

  static pathPointToPixels(point: TilePoint, tileSize = 64): { x: number; y: number } {
    return { x: (point.col + 0.5) * tileSize, y: (point.row + 0.5) * tileSize };
  }
}