import Phaser from 'phaser';

export interface PathSystemOptions {
  tileSize?: number;
  cols?: number;
  rows?: number;
}

export interface Waypoint {
  x: number;
  y: number;
}

export class PathSystem {
  readonly scene: Phaser.Scene;
  readonly tileSize: number;
  readonly cols: number;
  readonly rows: number;
  readonly map: string[][];
  readonly pathCells: { gx: number; gy: number }[];
  waypoints: Waypoint[] = [];
  tileSprites: Phaser.GameObjects.Image[] = [];

   // Ordered path cells from left edge (entry) to right edge (exit).
   // 15 cols x 8 rows, 64px tiles. Path is exactly 1 tile wide with 5 turns.
   // Turns (direction changes): right -> down -> right -> down -> right -> up -> right
   private static readonly PATH_ORDER: [number, number][] = [
     // Segment 1: enter at left (col 0), go RIGHT along row 3
     [0, 3], [1, 3], [2, 3], [3, 3], [4, 3], [5, 3],
     // Turn DOWN (turn 1)
     [5, 4], [5, 5], [5, 6],
     // Segment 2: go RIGHT along row 6 (turn 2 at end)
     [6, 6], [7, 6], [8, 6], [9, 6], [10, 6],
     // Turn UP (turn 3)
     [10, 5], [10, 4],
     // Segment 3: go RIGHT along row 4 (turn 4 at end)
     [11, 4], [12, 4], [13, 4],
     // Turn DOWN (turn 5)
     [13, 5], [13, 6], [13, 7],
     // Segment 4: go RIGHT along row 7 to exit at right edge
     [14, 7],
   ];

   // Build pads: 14 pads placed adjacent to path (never on path cells)
   // Each pad touches a path cell directly (N/S/E/W of a path cell).
   private static readonly BUILD_PADS: [number, number][] = [
     [0, 2], [2, 2], [4, 2], [5, 2], [11, 3],
     [1, 4], [3, 4], [10, 3], [9, 4], [8, 5],
     [7, 5], [12, 5], [12, 7], [14, 6],
   ];

  constructor(scene: Phaser.Scene, options: PathSystemOptions = {}) {
    this.scene = scene;
    this.tileSize = options.tileSize ?? 64;
    this.cols = options.cols ?? 15;
    this.rows = options.rows ?? 8;
    const parseResult = this.buildMap();
    this.map = parseResult.map;
    this.pathCells = parseResult.pathCells;
    this.waypoints = this.computeWaypoints();
  }

   buildMap(): { map: string[][]; pathCells: { gx: number; gy: number }[] } {
     const grid: string[][] = [];
     const pathCells: { gx: number; gy: number }[] = [];
     const pathSet = new Set(PathSystem.PATH_ORDER.map(([c, r]) => `${c},${r}`));
     const padSet = new Set(PathSystem.BUILD_PADS.map(([c, r]) => `${c},${r}`));

     // Seed path cells in order
     for (const [c, r] of PathSystem.PATH_ORDER) {
       pathCells.push({ gx: c, gy: r });
     }

     for (let r = 0; r < this.rows; r++) {
       const row: string[] = [];
       for (let c = 0; c < this.cols; c++) {
         const key = `${c},${r}`;
         if (padSet.has(key)) {
           row.push('b');
         } else if (pathSet.has(key)) {
           row.push('r');
         } else if (Math.random() < 0.08) {
           row.push(Math.random() < 0.5 ? 'd1' : 'd2');
         } else {
           row.push('g');
         }
       }
       grid.push(row);
     }

     return { map: grid, pathCells };
   }

  computeWaypoints(): Waypoint[] {
    const pts: Waypoint[] = [];
    const half = this.tileSize / 2;
    for (const pc of this.pathCells) {
      pts.push({ x: pc.gx * this.tileSize + half, y: pc.gy * this.tileSize + half });
    }
    return pts.length > 0 ? pts : [{ x: this.tileSize * this.cols / 2, y: 0 }];
  }

  renderMap(): void {
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        const x = c * this.tileSize + this.tileSize / 2;
        const y = r * this.tileSize + this.tileSize / 2;
        const tile = this.map[r][c];
        if (tile === 'r') {
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_dirt_path').setDepth(-10).setScale(1));
        } else if (tile === 'b') {
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_build_pad').setDepth(-9).setScale(1));
        } else if (tile === 'g') {
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_grass').setDepth(-10).setScale(1));
        } else if (tile === 'd1') {
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_grass').setDepth(-10).setScale(1));
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_bush_a').setDepth(-9).setScale(0.8));
        } else if (tile === 'd2') {
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_grass').setDepth(-10).setScale(1));
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_rock_a').setDepth(-9).setScale(0.8));
        } else {
          this.tileSprites.push(this.scene.add.image(x, y, 'tile_grass').setDepth(-10).setScale(1));
        }
      }
    }
  }

  getBuildPads(): { x: number; y: number; gx: number; gy: number }[] {
    const pads: { x: number; y: number; gx: number; gy: number }[] = [];
    for (let r = 0; r < this.rows; r++) {
      for (let c = 0; c < this.cols; c++) {
        if (this.map[r][c] === 'b') {
          pads.push({
            x: c * this.tileSize + this.tileSize / 2,
            y: r * this.tileSize + this.tileSize / 2,
            gx: c,
            gy: r,
          });
        }
      }
    }
    return pads;
  }

  getTileAt(worldX: number, worldY: number): { type: string; gx: number; gy: number; x: number; y: number } | null {
    const gx = Math.floor(worldX / this.tileSize);
    const gy = Math.floor(worldY / this.tileSize);
    if (gx < 0 || gx >= this.cols || gy < 0 || gy >= this.rows) return null;
    return {
      type: this.map[gy][gx],
      gx,
      gy,
      x: gx * this.tileSize + this.tileSize / 2,
      y: gy * this.tileSize + this.tileSize / 2,
    };
  }

  getPathLength(): number {
    let len = 0;
    for (let i = 1; i < this.waypoints.length; i++) {
      len += Phaser.Math.Distance.Between(
        this.waypoints[i - 1].x, this.waypoints[i - 1].y,
        this.waypoints[i].x, this.waypoints[i].y,
      );
    }
    return len;
  }

  getPositionAt(t: number): { x: number; y: number } {
    if (this.waypoints.length === 0) return { x: 0, y: 0 };
    if (this.waypoints.length === 1) return this.waypoints[0];
    const segLen = this.getPathLength();
    let dist = t * segLen;
    for (let i = 1; i < this.waypoints.length; i++) {
      const segStart = this.waypoints[i - 1];
      const segEnd = this.waypoints[i];
      const segDist = Phaser.Math.Distance.Between(segStart.x, segStart.y, segEnd.x, segEnd.y);
      if (dist <= segDist) {
        const u = segDist > 0 ? dist / segDist : 0;
        return {
          x: segStart.x + (segEnd.x - segStart.x) * u,
          y: segStart.y + (segEnd.y - segStart.y) * u,
        };
      }
      dist -= segDist;
    }
    return this.waypoints[this.waypoints.length - 1];
  }

  update(_time: number, _delta: number): void {
  }

  destroy(): void {
    this.tileSprites.forEach(s => { try { s.destroy(); } catch { } });
    this.tileSprites = [];
  }
}
