/**
 * PathFollower: builds the winding mountain path from waypoint data and
 * provides arc-length parameterized sampling so enemies can march along it.
 */
import {
  validatePathData,
  distanceToPath,
  type Waypoint,
} from './path_validator';

export interface PathSample {
  x: number;
  y: number;
  angle: number;
}

interface Segment {
  start: Waypoint;
  end: Waypoint;
  length: number;
  cumulative: number; // arc length at segment start
}

export class PathFollower {
  readonly waypoints: Waypoint[];
  readonly usedFallback: boolean;
  readonly validationErrors: string[];
  readonly totalLength: number;

  private segments: Segment[] = [];

  constructor(rawWaypoints: unknown) {
    const result = validatePathData(rawWaypoints);
    this.waypoints = result.waypoints;
    this.usedFallback = result.usedFallback;
    this.validationErrors = result.errors;
    this.totalLength = result.length;
    this.buildSegments();
  }

  private buildSegments(): void {
    this.segments = [];
    let cumulative = 0;
    for (let i = 1; i < this.waypoints.length; i++) {
      const start = this.waypoints[i - 1];
      const end = this.waypoints[i];
      const length = Math.hypot(end.x - start.x, end.y - start.y);
      this.segments.push({ start, end, length, cumulative });
      cumulative += length;
    }
  }

  /** Spawn point (first waypoint). */
  get spawn(): Waypoint {
    return this.waypoints[0];
  }

  /** Keep point (last waypoint). */
  get keep(): Waypoint {
    return this.waypoints[this.waypoints.length - 1];
  }

  /** Sample the path at arc-length distance `d` (clamped). */
  sample(distance: number): PathSample {
    const d = Math.max(0, Math.min(this.totalLength, distance));
    for (const seg of this.segments) {
      if (d <= seg.cumulative + seg.length || seg === this.segments[this.segments.length - 1]) {
        const t = seg.length > 0 ? (d - seg.cumulative) / seg.length : 0;
        return {
          x: seg.start.x + (seg.end.x - seg.start.x) * t,
          y: seg.start.y + (seg.end.y - seg.start.y) * t,
          angle: Math.atan2(seg.end.y - seg.start.y, seg.end.x - seg.start.x),
        };
      }
    }
    const k = this.keep;
    return { x: k.x, y: k.y, angle: 0 };
  }

  /** Minimum distance from a point to the path polyline. */
  distanceToPath(x: number, y: number): number {
    return distanceToPath(x, y, this.waypoints);
  }
}