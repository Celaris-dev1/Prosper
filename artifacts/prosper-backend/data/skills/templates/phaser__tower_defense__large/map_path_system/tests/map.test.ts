/**
 * Tests for the map/path system: path validation, arc-length sampling,
 * and build-spot placement rules.
 */
import { describe, it, expect } from 'vitest';

import {
  DEFAULT_WAYPOINTS,
  validatePath,
  validatePathData,
  computePathLength,
  distanceToPath,
} from '../systems/map/path_validator';
import { PathFollower } from '../systems/map/path_follower';
import { BuildSpots, TILE_SIZE, PATH_CLEARANCE } from '../systems/map/build_spots';
import { SpotIndex } from '../systems/map/spot_index';

const WORLD_W = 20 * TILE_SIZE;
const WORLD_H = 13 * TILE_SIZE;

describe('path_validator', () => {
  it('accepts the bundled default layout', () => {
    const result = validatePath(DEFAULT_WAYPOINTS, {
      bounds: { width: 20, height: 13 },
    });
    expect(result.valid).toBe(true);
    expect(result.errors).toHaveLength(0);
    expect(result.pathLength).toBeGreaterThan(0);
  });

  it('rejects malformed waypoint data and falls back', () => {
    const result = validatePathData('not-an-array');
    expect(result.usedFallback).toBe(true);
    expect(result.errors.length).toBeGreaterThan(0);
    expect(result.waypoints.length).toBeGreaterThan(1);
    expect(result.length).toBeGreaterThan(0);
  });

  it('computes path length', () => {
    const len = computePathLength([
      { x: 0, y: 0 },
      { x: 3, y: 4 },
    ]);
    expect(len).toBe(5);
  });

  it('measures distance to the path', () => {
    const d = distanceToPath(5, 0, [
      { x: 0, y: 0 },
      { x: 10, y: 0 },
    ]);
    expect(d).toBe(5);
  });
});

describe('PathFollower', () => {
  it('samples along the path by arc length', () => {
    const path = new PathFollower(DEFAULT_WAYPOINTS);
    expect(path.usedFallback).toBe(false);
    expect(path.totalLength).toBeGreaterThan(0);
    const s0 = path.sample(0);
    expect(s0.x).toBeCloseTo(DEFAULT_WAYPOINTS[0].x);
    expect(s0.y).toBeCloseTo(DEFAULT_WAYPOINTS[0].y);
    const sEnd = path.sample(path.totalLength);
    const keep = path.keep;
    expect(sEnd.x).toBeCloseTo(keep.x);
    expect(sEnd.y).toBeCloseTo(keep.y);
  });

  it('clamps out-of-range samples', () => {
    const path = new PathFollower(DEFAULT_WAYPOINTS);
    const beyond = path.sample(path.totalLength + 100);
    expect(beyond.x).toBeCloseTo(path.keep.x);
    const before = path.sample(-50);
    expect(before.x).toBeCloseTo(path.spawn.x);
  });

  it('falls back on garbage data', () => {
    const path = new PathFollower([{ x: 'a' }]);
    expect(path.usedFallback).toBe(true);
    expect(path.validationErrors.length).toBeGreaterThan(0);
    expect(path.waypoints.length).toBeGreaterThan(1);
  });
});

describe('BuildSpots', () => {
  it('rejects spots that overlap the path', () => {
    const path = new PathFollower(DEFAULT_WAYPOINTS);
    const spots = new BuildSpots(path, WORLD_W, WORLD_H);
    const s = path.sample(path.totalLength / 2);
    const result = spots.tryAddSpot(s.x, s.y);
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.reason).toBe('overlaps_path');
  });

  it('rejects out-of-bounds spots', () => {
    const path = new PathFollower(DEFAULT_WAYPOINTS);
    const spots = new BuildSpots(path, WORLD_W, WORLD_H);
    const result = spots.tryAddSpot(-100, -100);
    expect(result.ok).toBe(false);
    if (!result.ok) expect(result.reason).toBe('out_of_bounds');
  });

  it('auto-generates spots clear of the path', () => {
    const path = new PathFollower(DEFAULT_WAYPOINTS);
    const spots = new BuildSpots(path, WORLD_W, WORLD_H);
    expect(spots.listSpots().length).toBeGreaterThan(0);
    for (const spot of spots.listSpots()) {
      expect(path.distanceToPath(spot.x, spot.y)).toBeGreaterThanOrEqual(PATH_CLEARANCE);
    }
  });

  it('prevents double placement and supports release', () => {
    const path = new PathFollower(DEFAULT_WAYPOINTS);
    const spots = new BuildSpots(path, WORLD_W, WORLD_H);
    const free = spots.listSpots().find((s) => !spots.isOccupied(s.id));
    expect(free).toBeDefined();
    if (!free) return;
    const placed = spots.place(free.x, free.y, 'tower-1');
    expect(placed.ok).toBe(true);
    const again = spots.place(free.x, free.y, 'tower-2');
    expect(again.ok).toBe(false);
    expect(spots.release(free.id)).toBe(true);
    const rePlaced = spots.place(free.x, free.y, 'tower-3');
    expect(rePlaced.ok).toBe(true);
  });
});

describe('SpotIndex', () => {
  it('rejects spots too close to each other', () => {
    const index = new SpotIndex([{ x: 0, y: 0 }, { x: 100, y: 0 }]);
    const a = index.addSpot(500, 500);
    expect(a.ok).toBe(true);
    const b = index.addSpot(505, 505);
    expect(b.ok).toBe(false);
    if (!b.ok) expect(b.reason).toBe('too_close_to_spot');
  });

  it('rejects spots overlapping the path', () => {
    const index = new SpotIndex([{ x: 0, y: 0 }, { x: 100, y: 0 }]);
    const r = index.addSpot(50, 0);
    expect(r.ok).toBe(false);
    if (!r.ok) expect(r.reason).toBe('path_overlap');
  });
});