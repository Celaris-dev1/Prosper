// Level 1 layout in tile units (1 tile = TILE px). Row 0 is the top of the
// screen; the ground surface is row GROUND_ROW with fill below it.
//
// Reachability rules (from PLAYER tuning in core_config): a jump rises
// ~2.5 tiles and carries ~4 tiles, so every gap is <= 3 tiles wide and every
// floating platform is <= 2 rows above whatever it is reached from.
// Fairness rules: a spike keeps >= 3 ground tiles between it and a pit edge
// (clearing a spike must never drop you into a pit); enemy patrols never
// cross spike columns; and running off either end of a floating platform at
// full speed must land on spike-free ground (the landing zone grows with the
// drop height — see runOffTiles).

import { TILE, PLAYER, PHYSICS } from '../../../core_config/systems/core/config';

export interface Span { from: number; to: number }            // columns, `to` exclusive
export interface PlatformDef { row: number; col: number; len: number }
export interface Point { col: number; row: number }
export interface EnemyDef { col: number; minCol: number; maxCol: number }

export interface LevelData {
  name: string;
  widthTiles: number;
  heightTiles: number;
  groundRow: number;
  ground: Span[];
  platforms: PlatformDef[];
  spikes: number[];          // columns; spikes sit on the ground surface
  coins: Point[];
  enemies: EnemyDef[];
  playerStart: Point;
  flag: Point;
}

export const LEVEL_1: LevelData = {
  name: 'Grassy Hills',
  widthTiles: 96,
  heightTiles: 9,
  groundRow: 7,
  ground: [
    { from: 0, to: 14 },
    { from: 17, to: 30 },
    { from: 33, to: 47 },
    { from: 50, to: 62 },
    { from: 65, to: 80 },
    { from: 83, to: 96 },
  ],
  platforms: [
    { row: 5, col: 3, len: 3 },
    { row: 5, col: 20, len: 3 },
    { row: 3, col: 24, len: 2 },
    { row: 5, col: 36, len: 3 },
    { row: 3, col: 40, len: 3 },
    { row: 5, col: 54, len: 3 },
    { row: 5, col: 69, len: 3 },
    { row: 5, col: 86, len: 2 },
  ],
  spikes: [10, 42, 55, 75, 76, 92],
  coins: [
    { col: 3, row: 4 }, { col: 4, row: 4 }, { col: 5, row: 4 },
    { col: 7, row: 6 }, { col: 8, row: 6 },
    { col: 15, row: 5 }, { col: 16, row: 5 },
    { col: 21, row: 4 },
    { col: 24, row: 2 }, { col: 25, row: 2 },
    { col: 31, row: 5 }, { col: 32, row: 5 },
    { col: 37, row: 4 },
    { col: 40, row: 2 }, { col: 41, row: 2 }, { col: 42, row: 2 },
    { col: 48, row: 5 }, { col: 49, row: 5 },
    { col: 54, row: 4 }, { col: 55, row: 4 }, { col: 56, row: 4 },
    { col: 63, row: 5 }, { col: 64, row: 5 },
    { col: 70, row: 4 },
    { col: 73, row: 6 },
    { col: 81, row: 5 }, { col: 82, row: 5 },
    { col: 86, row: 4 }, { col: 87, row: 4 },
  ],
  enemies: [
    { col: 20, minCol: 19, maxCol: 22 },
    { col: 37, minCol: 35, maxCol: 41 },
    { col: 59, minCol: 57, maxCol: 61 },
    { col: 69, minCol: 67, maxCol: 72 },
    { col: 88, minCol: 86, maxCol: 90 },
  ],
  playerStart: { col: 2, row: 6 },
  flag: { col: 93, row: 6 },
};

// Tiles a player running at full speed travels while falling `dropRows`
// rows, plus the tile they land on.
export function runOffTiles(dropRows: number): number {
  const drop = dropRows * TILE;
  return Math.ceil((PLAYER.RUN_SPEED * Math.sqrt((2 * drop) / PHYSICS.GRAVITY)) / TILE) + 1;
}

// Throws on layouts that break the reachability rules above, so a bad edit
// fails at boot instead of producing an unwinnable level.
export function validateLevel(level: LevelData): void {
  const sorted = [...level.ground].sort((a, b) => a.from - b.from);
  for (let i = 1; i < sorted.length; i++) {
    const gap = sorted[i].from - sorted[i - 1].to;
    if (gap > 3) throw new Error(`level ${level.name}: gap of ${gap} tiles at column ${sorted[i - 1].to}`);
  }
  const onGround = (col: number) => sorted.some((s) => col >= s.from && col < s.to);
  for (const c of level.spikes) {
    const span = sorted.find((s) => c >= s.from && c < s.to);
    if (!span) throw new Error(`level ${level.name}: spike at column ${c} is over a pit`);
    const nearPit = (span.from > 0 && c - span.from < 3) || (span.to < level.widthTiles && span.to - 1 - c < 3);
    if (nearPit) throw new Error(`level ${level.name}: spike at column ${c} is within 3 tiles of a pit edge`);
  }
  for (const e of level.enemies) {
    const hit = level.spikes.find((c) => c >= e.minCol && c <= e.maxCol);
    if (hit !== undefined) throw new Error(`level ${level.name}: enemy patrol ${e.minCol}-${e.maxCol} crosses spike column ${hit}`);
  }
  for (const p of level.platforms) {
    const reach = runOffTiles(level.groundRow - p.row);
    const zones = [
      Array.from({ length: reach }, (_, i) => p.col + p.len + i),
      Array.from({ length: reach }, (_, i) => p.col - 1 - i),
    ];
    for (const cols of zones) {
      const bad = cols.find((c) => !onGround(c) || level.spikes.includes(c));
      if (bad !== undefined) {
        throw new Error(`level ${level.name}: running off platform at row ${p.row}, columns ${p.col}-${p.col + p.len - 1} lands on column ${bad} (pit or spike)`);
      }
    }
  }
  if (!onGround(level.playerStart.col) || !onGround(level.flag.col)) {
    throw new Error(`level ${level.name}: start and flag must stand on ground`);
  }
}
