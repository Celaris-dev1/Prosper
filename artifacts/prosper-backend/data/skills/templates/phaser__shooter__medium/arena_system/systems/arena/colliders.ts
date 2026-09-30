/**
 * Wall colliders for the arena edges, plus the startup validation/repair pass.
 *
 * Error handling contract (from unit summary):
 *  - At build time every collider's bounds are validated against the world
 *    size; mismatches are logged via console.warn and REPAIRED (re-fitted to
 *    the correct edge) rather than crashing the game.
 */
import Phaser from 'phaser';
import { ARENA } from './constants';

export interface WallRect {
  x: number;
  y: number;
  width: number;
  height: number;
  edge: 'top' | 'bottom' | 'left' | 'right';
}

export interface ColliderValidationResult {
  ok: boolean;
  repaired: number;
  issues: string[];
}

/**
 * Computes the four wall rectangles for a world of the given size.
 * Pure function — safe to unit test without a scene.
 */
export function computeWallRects(worldWidth: number, worldHeight: number, thickness: number): WallRect[] {
  const t = Math.max(8, thickness);
  const w = Math.max(256, worldWidth);
  const h = Math.max(256, worldHeight);
  return [
    { x: w / 2, y: t / 2, width: w, height: t, edge: 'top' },
    { x: w / 2, y: h - t / 2, width: w, height: t, edge: 'bottom' },
    { x: t / 2, y: h / 2, width: t, height: h, edge: 'left' },
    { x: w - t / 2, y: h / 2, width: t, height: h, edge: 'right' },
  ];
}

/**
 * Validates a list of wall rects against the world bounds. Any rect that is
 * out of bounds, zero-sized, or misplaced on its declared edge is logged and
 * repaired in place (a corrected copy is returned).
 */
export function validateAndRepairWalls(
  rects: WallRect[],
  worldWidth: number,
  worldHeight: number,
  thickness: number,
): { rects: WallRect[]; result: ColliderValidationResult } {
  const issues: string[] = [];
  let repaired = 0;
  const canonical = computeWallRects(worldWidth, worldHeight, thickness);
  const byEdge = new Map(canonical.map((r) => [r.edge, r]));

  const fixed: WallRect[] = rects.map((rect, i) => {
    if (!rect || typeof rect.x !== 'number' || typeof rect.y !== 'number') {
      issues.push(`wall[${i}]: malformed rect, replacing with canonical`);
      repaired++;
      return canonical[i % canonical.length];
    }
    const target = byEdge.get(rect.edge) ?? canonical[i % canonical.length];
    const outOfBounds =
      rect.x - rect.width / 2 < -1 ||
      rect.y - rect.height / 2 < -1 ||
      rect.x + rect.width / 2 > worldWidth + 1 ||
      rect.y + rect.height / 2 > worldHeight + 1;
    const degenerate = rect.width <= 0 || rect.height <= 0;
    const misplaced =
      Math.abs(rect.x - target.x) > 1 || Math.abs(rect.y - target.y) > 1 ||
      Math.abs(rect.width - target.width) > 1 || Math.abs(rect.height - target.height) > 1;
    if (outOfBounds || degenerate || misplaced) {
      issues.push(
        `wall[${i}] (${rect.edge}): outOfBounds=${outOfBounds} degenerate=${degenerate} misplaced=${misplaced} — repaired`,
      );
      repaired++;
      return { ...target };
    }
    return rect;
  });

  if (issues.length > 0) {
    console.warn('[arena] collider bounds mismatch detected — repaired:', issues);
  }
  return { rects: fixed, result: { ok: issues.length === 0, repaired, issues } };
}

/**
 * Builds the static physics wall group for a scene and runs the
 * validation/repair pass on the computed rects before creating bodies.
 * Returns the group plus the validation report.
 */
export function buildWallColliders(
  scene: Phaser.Scene,
  worldWidth: number = ARENA.WORLD_WIDTH,
  worldHeight: number = ARENA.WORLD_HEIGHT,
  thickness: number = ARENA.WALL_THICKNESS,
): { walls: Phaser.Physics.Arcade.StaticGroup; result: ColliderValidationResult } {
  const raw = computeWallRects(worldWidth, worldHeight, thickness);
  const { rects, result } = validateAndRepairWalls(raw, worldWidth, worldHeight, thickness);

  const walls = scene.physics.add.staticGroup();
  for (const rect of rects) {
    const wall = walls.create(rect.x, rect.y, 'background') as Phaser.Physics.Arcade.Image;
    wall.setDisplaySize(rect.width, rect.height);
    wall.setTint(0x3a2a4a);
    wall.setDepth(2);
    wall.setData('edge', rect.edge);
    wall.setData('isWall', true);
    wall.refreshBody();
  }
  return { walls, result };
}

/**
 * Clamps a position (entity center) to the arena interior, accounting for a
 * body radius. Used by the arena clamp pass each frame so enemies pressing
 * the player against a wall can never push them through the boundary.
 */
export function clampToArena(
  x: number,
  y: number,
  radius: number,
  worldWidth: number = ARENA.WORLD_WIDTH,
  worldHeight: number = ARENA.WORLD_HEIGHT,
): { x: number; y: number } {
  const r = Math.max(0, Number.isFinite(radius) ? radius : 0);
  const minX = r + ARENA.WALL_THICKNESS;
  const minY = r + ARENA.WALL_THICKNESS;
  const maxX = worldWidth - r - ARENA.WALL_THICKNESS;
  const maxY = worldHeight - r - ARENA.WALL_THICKNESS;
  return {
    x: Phaser.Math.Clamp(Number.isFinite(x) ? x : worldWidth / 2, minX, Math.max(minX, maxX)),
    y: Phaser.Math.Clamp(Number.isFinite(y) ? y : worldHeight / 2, minY, Math.max(minY, maxY)),
  };
}