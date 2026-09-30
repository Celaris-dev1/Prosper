/**
 * Build-spot index for Bastion Pass.
 *
 * Manages the buildable pads beside the mountain path: spatial indexing for
 * fast lookup, rejection of spots that overlap the path, and prevention of
 * double-placement on occupied spots.
 */

import {
  Waypoint,
  distanceToPath,
} from './path_validator';

export interface BuildSpot {
  id: string;
  /** Grid coordinates (tile units). */
  gx: number;
  gy: number;
  /** World/pixel coordinates (tile center). */
  x: number;
  y: number;
  occupied: boolean;
  towerId: string | null;
}

/** Alias kept for importers that refer to spot records as BuildSpotData. */
export type BuildSpotData = BuildSpot;

export interface SpotIndexConfig {
  tileSize: number;
  /** Minimum distance (pixels) a spot center must keep from the path polyline. */
  minPathDistance: number;
  /** Minimum distance (pixels) between two distinct spot centers. */
  minSpotSeparation: number;
}

export const DEFAULT_SPOT_CONFIG: SpotIndexConfig = {
  tileSize: 64,
  minPathDistance: 40,
  minSpotSeparation: 48,
};

export type AddSpotResult =
  | { ok: true; spot: BuildSpot }
  | { ok: false; reason: 'path_overlap' | 'too_close_to_spot' | 'out_of_bounds' };

export class SpotIndex {
  readonly config: SpotIndexConfig;
  private path: Waypoint[];
  private spots: BuildSpot[] = [];
  private byId = new Map<string, BuildSpot>();
  private byCell = new Map<string, BuildSpot[]>();
  private nextId = 0;
  private bounds: { width: number; height: number };

  constructor(
    path: Waypoint[],
    config: Partial<SpotIndexConfig> = {},
    bounds: { width: number; height: number } = { width: 1280, height: 832 },
  ) {
    this.path = path;
    this.bounds = bounds;
    this.config = { ...DEFAULT_SPOT_CONFIG, ...config };
  }

  private cellKey(x: number, y: number): string {
    const cell = this.config.minSpotSeparation;
    return `${Math.floor(x / cell)}:${Math.floor(y / cell)}`;
  }

  private indexSpot(spot: BuildSpot): void {
    const key = this.cellKey(spot.x, spot.y);
    let bucket = this.byCell.get(key);
    if (!bucket) {
      bucket = [];
      this.byCell.set(key, bucket);
    }
    bucket.push(spot);
  }

  /**
   * Register a build spot. Rejects spots that overlap the path polyline,
   * sit too close to an existing spot, or fall outside the world bounds.
   */
  addSpot(x: number, y: number): AddSpotResult {
    if (
      !Number.isFinite(x) || !Number.isFinite(y) ||
      x < 0 || y < 0 ||
      x > this.bounds.width || y > this.bounds.height
    ) {
      return { ok: false, reason: 'out_of_bounds' };
    }
    if (distanceToPath(x, y, this.path) < this.config.minPathDistance) {
      return { ok: false, reason: 'path_overlap' };
    }
    const cell = this.config.minSpotSeparation;
    const cx = Math.floor(x / cell);
    const cy = Math.floor(y / cell);
    for (let ox = -1; ox <= 1; ox++) {
      for (let oy = -1; oy <= 1; oy++) {
        const bucket = this.byCell.get(`${cx + ox}:${cy + oy}`);
        if (!bucket) continue;
        for (const other of bucket) {
          if (Math.hypot(other.x - x, other.y - y) < this.config.minSpotSeparation) {
            return { ok: false, reason: 'too_close_to_spot' };
          }
        }
      }
    }
    const spot: BuildSpot = {
      id: `spot-${this.nextId++}`,
      gx: Math.floor(x / this.config.tileSize),
      gy: Math.floor(y / this.config.tileSize),
      x,
      y,
      occupied: false,
      towerId: null,
    };
    this.spots.push(spot);
    this.byId.set(spot.id, spot);
    this.indexSpot(spot);
    return { ok: true, spot };
  }

  /** All registered spots. */
  list(): BuildSpot[] {
    return this.spots.slice();
  }

  get count(): number {
    return this.spots.length;
  }

  getById(id: string): BuildSpot | undefined {
    return this.byId.get(id);
  }

  /** Nearest unoccupied spot to a world position, if any. */
  nearestFree(x: number, y: number, maxDistance = this.config.tileSize * 1.5): BuildSpot | undefined {
    let best: BuildSpot | undefined;
    let bestDist = maxDistance;
    for (const s of this.spots) {
      if (s.occupied) continue;
      const d = Math.hypot(s.x - x, s.y - y);
      if (d < bestDist) {
        bestDist = d;
        best = s;
      }
    }
    return best;
  }

  /** Mark a spot occupied by a tower. Returns false if already occupied. */
  occupy(id: string, towerId: string): boolean {
    const spot = this.byId.get(id);
    if (!spot || spot.occupied) return false;
    spot.occupied = true;
    spot.towerId = towerId;
    return true;
  }

  /** Release a spot back to the buildable pool. */
  release(id: string): boolean {
    const spot = this.byId.get(id);
    if (!spot || !spot.occupied) return false;
    spot.occupied = false;
    spot.towerId = null;
    return true;
  }
}