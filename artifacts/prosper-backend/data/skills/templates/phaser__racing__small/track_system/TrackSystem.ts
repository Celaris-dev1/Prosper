import Phaser from 'phaser';
import { ensureArt, paintWorld, paintMinimap, placeProps, standTiles, WorldSpec } from './TrackArt';

export interface TrackSystemOptions {
  width?: number;
  height?: number;
  maxSpeed?: number;
  trackIndex?: number;
}

export interface Waypoint {
  x: number;
  y: number;
  radius: number;
}

const TS = 128;

// Legend:
// '.' grass (land_grass11, ~20% land_grass04)
// '-' road_asphalt02 (horizontal straight)
// '|' road_asphalt01 (vertical straight)
// 'S' road_asphalt43 (horizontal start/finish line)
// 'a' = road_asphalt05 rot 0 (top-left corner)
// 'b' = road_asphalt05 rot 90 (top-right)
// 'c' = road_asphalt05 rot 180 (bottom-right)
// 'd' = road_asphalt05 rot 270 (bottom-left)

const CORNER_TEX = 'road_corner_tl';
const STRAIGHT_H_TEX = 'road_straight_h';
const STRAIGHT_V_TEX = 'road_straight_v';
const FINISH_TEX = 'tr_finish';
const GANTRY_TEX = 'tr_gantry';
const BOOST_TEX = 'tr_boost';
const WALL_TEX = 'tr_wall';
const MINIMAP_MAX_W = 112;
const MINIMAP_MAX_H = 96;

const ROAD_CHARS = new Set(['-', '|', 'S', 'a', 'b', 'c', 'd']);

function tileForChar(ch: string): { tex: string; rot: number } | null {
  switch (ch) {
    case '.': return { tex: GRASS_TEX, rot: 0 };
    case '-': return { tex: STRAIGHT_H_TEX, rot: 0 };
    case '|': return { tex: STRAIGHT_V_TEX, rot: 0 };
    case 'S': return { tex: FINISH_H_TEX, rot: 0 };
    case 'a': return { tex: CORNER_TEX, rot: 0 };
    case 'b': return { tex: CORNER_TEX, rot: 90 };
    case 'c': return { tex: CORNER_TEX, rot: 180 };
    case 'd': return { tex: CORNER_TEX, rot: 270 };
    default: return null;
  }
}

function isRoad(ch: string): boolean {
  return ROAD_CHARS.has(ch);
}

// Track maps (one char = one 128x128 tile, race direction clockwise)
const TRACK1_MAP: string[] = [
  '..................',
  '.a------S-----b...',
  '.|............|...',
  '.|............|...',
  '.|............|...',
  '.|............|...',
  '.d------------c...',
  '..................',
];

const TRACK2_MAP: string[] = [
  '....................',
  '.a-------b..........',
  '.|.......|..........',
  '.|.......d-------b..',
  '.|...............|..',
  '.|...............|..',
  '.d-----S---------c..',
  '....................',
];

const TRACK3_MAP: string[] = [
  '.....................',
  '.a-----b.....a-----b.',
  '.|.....|.....|.....|.',
  '.|.....d-----c.....|.',
  '.|.................|.',
  '.d--------S--------c.',
  '.....................',
];

const ALL_TRACKS: string[][] = [TRACK1_MAP, TRACK2_MAP, TRACK3_MAP];
const MAP_H = ALL_TRACKS[0].length;
const MAP_W = Math.max(...ALL_TRACKS.map(t => Math.max(...t.map(r => r.length))));

function getMapWidth(trackMap: string[]): number {
  return Math.max(...trackMap.map(r => r.length));
}

function getMapHeight(trackMap: string[]): number {
  return trackMap.length;
}

function charAt(trackMap: string[], x: number, y: number): string {
  if (y < 0 || y >= trackMap.length) return '.';
  const row = trackMap[y];
  if (x < 0 || x >= row.length) return '.';
  return row[x];
}

// Trace the road loop clockwise starting at S, returning world-center points
function traceRoadLoop(trackMap: string[]): { x: number; y: number }[] {
  const mw = getMapWidth(trackMap);
  const mh = getMapHeight(trackMap);

  // Find S tile
  let sx = -1, sy = -1;
  for (let y = 0; y < mh; y++) {
    for (let x = 0; x < mw; x++) {
      if (charAt(trackMap, x, y) === 'S') { sx = x; sy = y; }
    }
  }
  if (sx < 0 || sy < 0) return [];

  // For horizontal S, clockwise means going right first
  let dx = 1, dy = 0;
  // Current position (tile coords)
  let cx = sx, cy = sy;

  const pts: { x: number; y: number }[] = [];
  const center = (x: number, y: number) => ({ x: x * TS + TS / 2, y: y * TS + TS / 2 });

  // Start at S, add center of S tile
  pts.push(center(cx, cy));

  const visited = new Set<string>();
  visited.add(`${cx},${cy}`);

  // Follow the loop: at each step, try to go straight, then turn right, then left
  let safety = 1000;
  while (safety-- > 0) {
    // Try straight first
    let nx = cx + dx, ny = cy + dy;
    if (isRoad(charAt(trackMap, nx, ny))) {
      cx = nx; cy = ny;
    } else {
      // Try turning right (clockwise): dx=-dy, dy=dx
      const rdx = -dy, rdy = dx;
      nx = cx + rdx; ny = cy + rdy;
      if (isRoad(charAt(trackMap, nx, ny))) {
        dx = rdx; dy = rdy;
        cx = nx; cy = ny;
      } else {
        // Try turning left: dx=dy, dy=-dx
        const lx = dy, ly = -dx;
        nx = cx + lx; ny = cy + ly;
        if (isRoad(charAt(trackMap, nx, ny))) {
          dx = lx; dy = ly;
          cx = nx; cy = ny;
        } else {
          break; // stuck
        }
      }
    }

    const key = `${cx},${cy}`;
    if (visited.has(key)) {
      break; // back to start or looped
    }
    visited.add(key);
    pts.push(center(cx, cy));
  }

  // Close the loop by adding S again if not already last
  if (pts.length > 0) {
    pts.push(pts[0]);
  }

  return pts;
}

// Find the S tile in a track map
function findStartTile(trackMap: string[]): { x: number; y: number } | null {
  const mw = getMapWidth(trackMap);
  const mh = getMapHeight(trackMap);
  for (let y = 0; y < mh; y++) {
    for (let x = 0; x < mw; x++) {
      if (charAt(trackMap, x, y) === 'S') return { x, y };
    }
  }
  return null;
}

// Find the starting direction (clockwise). S is horizontal, so clockwise goes right.
function getStartDirection(trackMap: string[], sx: number, sy: number): { dx: number; dy: number } {
  // Check right first (clockwise on horizontal S going right)
  if (isRoad(charAt(trackMap, sx + 1, sy))) return { dx: 1, dy: 0 };
  // Check left
  if (isRoad(charAt(trackMap, sx - 1, sy))) return { dx: -1, dy: 0 };
  // Check down
  if (isRoad(charAt(trackMap, sx, sy + 1))) return { dx: 0, dy: 1 };
  // Check up
  return { dx: 0, dy: -1 };
}

// Compute the two tiles just BEFORE S in the clockwise loop direction
function getPreStartTiles(trackMap: string[], sx: number, sy: number): { x: number; y: number }[] {
  const dir = getStartDirection(trackMap, sx, sy);
  // The tile just before S in the loop is opposite to the start direction
  const bx = sx - dir.dx;
  const by = sy - dir.dy;
  const bx2 = sx - 2 * dir.dx;
  const by2 = sy - 2 * dir.dy;
  const result: { x: number; y: number }[] = [];
  if (isRoad(charAt(trackMap, bx, by))) result.push({ x: bx, y: by });
  if (isRoad(charAt(trackMap, bx2, by2))) result.push({ x: bx2, y: by2 });
  return result;
}

// Rotation in Phaser: 0 = facing up, PI/2 = facing right, PI = facing down, -PI/2 = facing left
function directionToRotation(dx: number, dy: number): number {
  if (dx > 0) return Math.PI / 2;
  if (dy > 0) return Math.PI;
  if (dx < 0) return -Math.PI / 2;
  return 0;
}

export class TrackSystem {
  readonly scene: Phaser.Scene;
  readonly mapWidth: number;
  readonly mapHeight: number;
  readonly tileSize: number = TS;
  readonly mapPixelWidth: number;
  readonly mapPixelHeight: number;
  readonly checkpoints: Waypoint[] = [];
  readonly checkpointLayers: Phaser.GameObjects.Container[] = [];
  readonly centerLine: { x: number; y: number }[];
  readonly startPosition: { x: number; y: number; rotation: number } = { x: 0, y: 0, rotation: 0 };

  private readonly trackMap: string[];
  private readonly background: Phaser.GameObjects.Image;
  private readonly worldKey: string;
  private readonly boostPads: Phaser.GameObjects.Image[] = [];
  private readonly skidLayer: Phaser.GameObjects.RenderTexture;
  private readonly skidStamp: Phaser.GameObjects.Image;
  private readonly gantry: Phaser.GameObjects.Image;
  /** Static minimap picture of the whole circuit; scale = world pixels to minimap pixels. */
  readonly minimapKey: string;
  readonly minimapScale: number;
  private readonly roadChars: string[][];
  private readonly barriers: Phaser.Physics.Arcade.StaticGroup;
  private readonly cones: Phaser.Physics.Arcade.StaticGroup;
  private readonly trees: Phaser.GameObjects.Image[] = [];
  private readonly finishLine: Phaser.GameObjects.Image;
  private readonly checkpointSprites: Phaser.GameObjects.Image[] = [];
  private readonly startTiles: { x: number; y: number }[];
  private readonly startRotation: number;
  private lapsCompleted = 0;
  private nextCheckpointIndex = 0;
  private raceStarted = false;
  private countdownText: Phaser.GameObjects.Text | null = null;
  private destroyed = false;

  constructor(scene: Phaser.Scene, options: TrackSystemOptions = {}) {
    this.scene = scene;
    const trackIndex = options.trackIndex ?? 0;
    const idx = Math.max(0, Math.min(trackIndex, ALL_TRACKS.length - 1));
    this.trackMap = ALL_TRACKS[idx];
    this.mapWidth = getMapWidth(this.trackMap);
    this.mapHeight = getMapHeight(this.trackMap);
    this.mapPixelWidth = this.mapWidth * TS;
    this.mapPixelHeight = this.mapHeight * TS;

    // Build char grid
    this.roadChars = [];
    for (let y = 0; y < this.mapHeight; y++) {
      const row: string[] = [];
      for (let x = 0; x < this.mapWidth; x++) {
        row.push(charAt(this.trackMap, x, y));
      }
      this.roadChars.push(row);
    }

    scene.physics.world.setBounds(0, 0, this.mapPixelWidth, this.mapPixelHeight);

    // Compute waypoints by tracing the road loop
    this.centerLine = traceRoadLoop(this.trackMap);

    // Find S tile and compute start grid
    const sTile = findStartTile(this.trackMap);
    if (sTile) {
      this.startTiles = getPreStartTiles(this.trackMap, sTile.x, sTile.y);
      const dir = getStartDirection(this.trackMap, sTile.x, sTile.y);
      this.startRotation = directionToRotation(dir.dx, dir.dy);
      this.startPosition = {
        x: this.startTiles[1] ? this.startTiles[1].x * TS + TS / 2 : sTile.x * TS + TS / 2,
        y: this.startTiles[1] ? this.startTiles[1].y * TS + TS / 2 : sTile.y * TS + TS / 2,
        rotation: this.startRotation,
      };
    } else {
      this.startTiles = [];
      this.startRotation = Math.PI / 2;
    }

    // Painted world: grass, kerbs, asphalt and markings in one texture.
    ensureArt(scene);
    const spec = this.worldSpec();
    this.worldKey = 'tr_world_' + idx;
    const worldTex = paintWorld(scene, { ...spec, key: this.worldKey });
    this.background = scene.add.image(0, 0, this.worldKey).setOrigin(0).setDepth(-10);

    const mmFit = Math.min(MINIMAP_MAX_W / this.mapPixelWidth, MINIMAP_MAX_H / this.mapPixelHeight);
    this.minimapScale = mmFit;
    this.minimapKey = 'tr_minimap_' + idx;
    paintMinimap(scene, this.minimapKey, worldTex, this.mapPixelWidth, this.mapPixelHeight,
      Math.round(this.mapPixelWidth * mmFit * 2), Math.round(this.mapPixelHeight * mmFit * 2));

    // Skid marks layer: stamped under the cars while drifting.
    this.skidLayer = scene.add.renderTexture(0, 0, this.mapPixelWidth, this.mapPixelHeight).setOrigin(0).setDepth(-7);
    this.skidStamp = scene.make.image({ key: 'tr_skid', add: false }) as Phaser.GameObjects.Image;

    this.barriers = scene.physics.add.staticGroup();
    this.cones = scene.physics.add.staticGroup();
    this.generateBarriers();
    this.generateTrees();
    this.generateCones();

    // Finish line image at S position
    const finishX = sTile ? sTile.x * TS + TS / 2 : 0;
    const finishY = sTile ? sTile.y * TS + TS / 2 : 0;
    this.finishLine = scene.add.image(finishX, finishY, FINISH_TEX).setDepth(15).setScale(TS / 128);
    // Start gantry across the road at S (rotated when the road runs vertically there).
    const sVertical = sTile
      ? !isRoad(charAt(this.trackMap, sTile.x - 1, sTile.y)) && !isRoad(charAt(this.trackMap, sTile.x + 1, sTile.y)) && (isRoad(charAt(this.trackMap, sTile.x, sTile.y - 1)) || isRoad(charAt(this.trackMap, sTile.x, sTile.y + 1)))
      : false;
    this.gantry = scene.add.image(finishX, finishY, GANTRY_TEX).setDepth(16).setRotation(sVertical ? Math.PI / 2 : 0);

    this.generateCheckpoints();

    scene.events.once(Phaser.Scenes.Events.SHUTDOWN, () => this.destroy(), this);
    scene.events.once(Phaser.Scenes.Events.DESTROY, () => this.destroy(), this);
  }

  /** Road test used by the painter and the decoration placer (out of bounds = grass). */
  private worldSpec(): WorldSpec {
    return {
      key: this.worldKey || '',
      cols: this.mapWidth,
      rows: this.mapHeight,
      tile: TS,
      roadAt: (tx: number, ty: number) => tx >= 0 && ty >= 0 && tx < this.mapWidth && ty < this.mapHeight && isRoad(this.roadChars[ty][tx]),
      loop: this.centerLine,
      seed: this.mapWidth * 131 + this.mapHeight * 17 + (this.trackMap[0] ? this.trackMap[0].length : 0),
    };
  }

  private generateBarriers(): void {
    // For single-tile-wide tracks, place barriers on grass tiles adjacent to
    // road tiles (outside the track), NOT on road tiles themselves.
    for (let y = 0; y < this.mapHeight; y++) {
      for (let x = 0; x < this.mapWidth; x++) {
        const ch = this.roadChars[y][x];
        if (isRoad(ch)) continue; // skip road tiles
        // Check if any neighbor is a road tile
        const above = y > 0 && isRoad(charAt(this.trackMap, x, y - 1));
        const below = y < this.mapHeight - 1 && isRoad(charAt(this.trackMap, x, y + 1));
        const left = x > 0 && isRoad(charAt(this.trackMap, x - 1, y));
        const right = x < this.mapWidth - 1 && isRoad(charAt(this.trackMap, x + 1, y));
        if (above || below || left || right) {
          const bx = x * TS + TS / 2;
          const by = y * TS + TS / 2;
          const b = this.barriers.create(bx, by, WALL_TEX);
          b.setDepth(4);
          b.setScale(0.4);
          // Tyre wall runs along the road: turn it when the road is above/below.
          if ((left || right) && !(above || below)) b.setRotation(Math.PI / 2);
          const body = b.body as Phaser.Physics.Arcade.Body;
          if (body) body.setSize(50, 20, true);
        }
      }
    }
  }

  private generateTrees(): void {
    // Off-track decoration (trees, bushes, rocks, tyre stacks) painted as sprites above the grass.
    const blocked = standTiles(this.worldSpec());
    for (const img of placeProps(this.scene, this.worldSpec(), blocked, 3)) this.trees.push(img);
  }

  private generateCones(): void {
    for (let y = 0; y < this.mapHeight; y++) {
      for (let x = 0; x < this.mapWidth; x++) {
        if (this.roadChars[y][x] === '.' && Math.random() < 0.04) {
          const wx = x * TS + TS / 2;
          const wy = y * TS + TS / 2;
          const c = this.cones.create(wx, wy, 'cone');
          c.setDepth(4);
          c.setScale(0.8);
          const body = c.body as Phaser.Physics.Arcade.Body;
          if (body) body.setCircle(18);
        }
      }
    }
  }

  private generateCheckpoints(): void {
    // Checkpoints = every 4th road tile in the loop, starting at S
    for (let i = 0; i < this.centerLine.length; i += 4) {
      const pt = this.centerLine[i];
      if (!pt) continue;
      const wp: Waypoint = { x: pt.x, y: pt.y, radius: 120 };
      this.checkpoints.push(wp);
      // Shown as a glowing boost pad pointing along the racing line.
      const next = this.centerLine[i + 1] || this.centerLine[0];
      const heading = next ? Math.atan2(next.y - pt.y, next.x - pt.x) + Math.PI / 2 : 0;
      const img = this.scene.add.image(wp.x, wp.y, BOOST_TEX).setDepth(12).setScale(0.62).setRotation(heading).setAlpha(0.7);
      this.checkpointSprites.push(img);
      this.boostPads.push(img);
      this.scene.tweens.add({ targets: img, alpha: { from: 0.45, to: 1 }, duration: 650, yoyo: true, repeat: -1, delay: (i / 4) * 70 });
    }
  }

  /** Visual only: stamps a tyre mark under the car. */
  stampSkid(x: number, y: number, rotation: number): void {
    try {
      this.skidStamp.setPosition(x, y).setRotation(rotation).setAlpha(0.75);
      this.skidLayer.draw(this.skidStamp);
    } catch { /* decoration only */ }
  }

  startCountdown(onComplete: () => void): void {
    const { width, height } = this.scene.scale;
    this.countdownText = this.scene.add.text(width / 2, height * 0.38, '3', {
      fontFamily: 'Arial Black, Arial, sans-serif', fontSize: '80px', color: '#ffe47a', stroke: '#000', strokeThickness: 8,
    }).setOrigin(0.5).setDepth(60);
    this.countdownText.setAlpha(0.6);
    this.scene.tweens.add({
      targets: this.countdownText, alpha: 0, duration: 400, yoyo: true,
      repeat: 2, onComplete: () => {
        if (this.countdownText) this.countdownText.destroy();
        this.countdownText = null;
        this.raceStarted = true;
        this.lapsCompleted = 0;
        this.nextCheckpointIndex = 1;
        onComplete();
      },
    });
    this.scene.time.delayedCall(500, () => { if (this.countdownText) this.countdownText.setText('2'); });
    this.scene.time.delayedCall(1000, () => { if (this.countdownText) this.countdownText.setText('1'); });
    this.scene.time.delayedCall(1500, () => { if (this.countdownText) this.countdownText.setText('GO'); });
  }

  updateCheckpoint(car: { x: number; y: number; rotation: number }, onLapComplete?: () => void): void {
    if (!this.checkpoints.length || !this.raceStarted) return;
    const cp = this.checkpoints[this.nextCheckpointIndex];
    if (!cp) return;
    const dx = car.x - cp.x, dy = car.y - cp.y;
    if (Math.hypot(dx, dy) < cp.radius) {
      this.nextCheckpointIndex++;
      if (this.nextCheckpointIndex >= this.checkpoints.length) {
        this.lapsCompleted++;
        this.nextCheckpointIndex = 1;
        this.finishLine.setAlpha(0.3);
        this.scene.tweens.add({ targets: this.finishLine, alpha: 1, duration: 300 });
        if (this.lapsCompleted >= 3) {
          this.raceStarted = false;
          onLapComplete?.();
        }
      }
    }
  }

  getTileAt(worldX: number, worldY: number): number {
    const tx = Math.floor(worldX / TS);
    const ty = Math.floor(worldY / TS);
    if (tx < 0 || tx >= this.mapWidth || ty < 0 || ty >= this.mapHeight) return 0;
    return isRoad(this.roadChars[ty][tx]) ? 1 : 0;
  }

  getWaypointCount(): number { return this.centerLine.length; }
  getWaypointAt(index: number): { x: number; y: number } | null {
    return index >= 0 && index < this.centerLine.length ? this.centerLine[index] : null;
  }
  getWaypoints(): { x: number; y: number }[] { return this.centerLine.slice(); }
  getStartPosition(): { x: number; y: number; rotation: number } { return this.startPosition; }

  getStartGridPositions(count: number): { x: number; y: number; rotation: number }[] {
    const positions: { x: number; y: number; rotation: number }[] = [];
    if (this.startTiles.length === 0) return positions;

    // startTiles ordered: [0] = closest to S (front row), [1] = furthest (back row)
    // Two abreast per tile: ~40px side offset, ~60px between rows
    const front = this.startTiles[0];
    const back = this.startTiles[1] || this.startTiles[0];

    // Layout for 4 cars: back row (2 cars) + front row (2 cars)
    // [0] = back-left (player slot), [1] = back-right, [2] = front-left, [3] = front-right
    const layout = [
      { tile: back, side: -1 },  // back-left
      { tile: back, side: 1 },   // back-right
      { tile: front, side: -1 }, // front-left
      { tile: front, side: 1 },  // front-right
    ];

    // Rows are separate tiles along the race direction; "side" is across it.
    // The old code always offset sideways in x and by rows in y, which only
    // fits vertical start straights: on a horizontal one the cars piled up.
    let fx = front.x - back.x, fy = front.y - back.y;
    if (fx === 0 && fy === 0) { fx = Math.round(Math.cos(this.startRotation)); fy = Math.round(Math.sin(this.startRotation)); }
    const len = Math.hypot(fx, fy) || 1;
    fx /= len; fy /= len;
    const sx = -fy, sy = fx;
    for (let i = 0; i < count && i < layout.length; i++) {
      const slot = layout[i];
      if (!slot.tile) continue;
      const tx = slot.tile.x * TS + TS / 2;
      const ty = slot.tile.y * TS + TS / 2;
      positions.push({
        x: tx + sx * slot.side * 26,
        y: ty + sy * slot.side * 26,
        rotation: this.startRotation,
      });
    }
    return positions;
  }

  get lapCount(): number { return this.lapsCompleted; }
  get raceActive(): boolean { return this.raceStarted; }

  resetRace(): void {
    this.raceStarted = false;
    this.lapsCompleted = 0;
    this.nextCheckpointIndex = 1;
    this.finishLine.setAlpha(0);
  }

  destroy(): void {
    if (this.destroyed) return;
    this.destroyed = true;
    this.barriers.destroy();
    this.cones.destroy();
    this.checkpointSprites.forEach(s => s.destroy());
    this.finishLine.destroy();
    this.gantry.destroy();
    this.boostPads.forEach(p => p.destroy());
    this.trees.forEach(t => t.destroy());
    this.background.destroy();
    this.skidLayer.destroy();
    this.skidStamp.destroy();
  }
}
