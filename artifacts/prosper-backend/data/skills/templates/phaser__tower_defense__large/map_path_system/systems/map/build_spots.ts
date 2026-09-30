/**
 * BuildSpots: manages build spots beside the path. Rejects candidate spots
 * that overlap the path itself, prevents double-placement on occupied spots,
 * and exposes occupancy queries for the tower system.
 */
import { PathFollower } from './path_follower';
import { SpotIndex, type BuildSpotData } from './spot_index';

export const TILE_SIZE = 64;
/** Minimum clearance between a build spot center and the path centerline. */
export const PATH_CLEARANCE = 44;

export interface SpotCandidate {
  x: number;
  y: number;
}

export type PlacementResult =
  | { ok: true; spot: BuildSpotData }
  | { ok: false; reason: 'overlaps_path' | 'duplicate' | 'out_of_bounds' };

export class BuildSpots {
  readonly index: SpotIndex;
  private path: PathFollower;
  private occupied = new Set<string>();
  private nextId = 0;
  private width: number;
  private height: number;

  constructor(path: PathFollower, width: number, height: number, candidates?: SpotCandidate[]) {
    this.path = path;
    this.width = width;
    this.height = height;
    this.index = new SpotIndex(
      path.waypoints,
      { tileSize: TILE_SIZE, minPathDistance: PATH_CLEARANCE },
      { width, height },
    );
    if (candidates) {
      for (const c of candidates) this.tryAddSpot(c.x, c.y);
    } else {
      this.generateAlongPath(path);
    }
  }

  /** Auto-generate candidate spots flanking each path segment. */
  private generateAlongPath(path: PathFollower): void {
    const step = TILE_SIZE * 2;
    for (let d = TILE_SIZE; d < path.totalLength - TILE_SIZE * 0.5; d += step) {
      const s = path.sample(d);
      const nx = -Math.sin(s.angle);
      const ny = Math.cos(s.angle);
      const offset = TILE_SIZE * 1.25;
      this.tryAddSpot(s.x + nx * offset, s.y + ny * offset);
      this.tryAddSpot(s.x - nx * offset, s.y - ny * offset);
    }
  }

  /** Validate and register a spot. Overlapping the path is rejected. */
  tryAddSpot(x: number, y: number): PlacementResult {
    if (
      !Number.isFinite(x) || !Number.isFinite(y) ||
      x < TILE_SIZE / 2 || y < TILE_SIZE / 2 ||
      x > this.width - TILE_SIZE / 2 || y > this.height - TILE_SIZE / 2
    ) {
      return { ok: false, reason: 'out_of_bounds' };
    }
    if (this.path.distanceToPath(x, y) < PATH_CLEARANCE) {
      return { ok: false, reason: 'overlaps_path' };
    }
    const result = this.index.addSpot(x, y);
    if (!result.ok) {
      return { ok: false, reason: result.reason === 'path_overlap' ? 'overlaps_path' : 'duplicate' };
    }
    return { ok: true, spot: result.spot };
  }

  /** Attempt to place a tower on the nearest free spot to (x, y). */
  place(x: number, y: number, towerId?: string): PlacementResult {
    const spot = this.index.nearestFree(x, y);
    if (!spot) return { ok: false, reason: 'duplicate' };
    const id = towerId ?? `tower-${this.nextId++}`;
    if (!this.index.occupy(spot.id, id)) {
      return { ok: false, reason: 'duplicate' };
    }
    this.occupied.add(spot.id);
    return { ok: true, spot };
  }

  /** Release an occupied spot. */
  release(spotId: string): boolean {
    if (!this.occupied.has(spotId)) return false;
    this.occupied.delete(spotId);
    return this.index.release(spotId);
  }

  /** Whether a spot id is currently occupied. */
  isOccupied(spotId: string): boolean {
    return this.occupied.has(spotId);
  }

  /** All registered spots. */
  listSpots(): BuildSpotData[] {
    return this.index.list();
  }
}