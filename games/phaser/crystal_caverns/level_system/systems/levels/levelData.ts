export type LevelId = 'surface' | 'cave' | 'fortress';

export interface TilePoint {
  col: number;
  row: number;
}

export interface GroundSpan {
  from: number;
  to: number;
}

export interface PlatformDefinition {
  col: number;
  row: number;
  length: number;
  path?: TilePoint[];
  speed?: number;
}

export interface LevelDefinition {
  id: LevelId;
  name: string;
  widthTiles: number;
  heightTiles: number;
  groundRow: number;
  ground: GroundSpan[];
  platforms: PlatformDefinition[];
  spikes: TilePoint[];
  playerStart: TilePoint;
  checkpoint: TilePoint;
  goal: TilePoint;
}

const surface: LevelDefinition = {
  id: 'surface',
  name: 'Grassy Surface',
  widthTiles: 72,
  heightTiles: 12,
  groundRow: 9,
  ground: [
    { from: 0, to: 14 },
    { from: 17, to: 31 },
    { from: 34, to: 49 },
    { from: 52, to: 72 },
  ],
  platforms: [
    { col: 5, row: 6, length: 3 },
    { col: 21, row: 6, length: 3 },
    { col: 38, row: 6, length: 3 },
    { col: 56, row: 6, length: 3 },
    { col: 43, row: 4, length: 2, path: [{ col: 42, row: 4 }, { col: 46, row: 4 }], speed: 72 },
  ],
  spikes: [
    { col: 8, row: 8 },
    { col: 25, row: 8 },
    { col: 41, row: 8 },
    { col: 59, row: 8 },
  ],
  playerStart: { col: 2, row: 8 },
  checkpoint: { col: 36, row: 8 },
  goal: { col: 69, row: 8 },
};

const cave: LevelDefinition = {
  id: 'cave',
  name: 'Underground Cave',
  widthTiles: 80,
  heightTiles: 14,
  groundRow: 11,
  ground: [
    { from: 0, to: 16 },
    { from: 19, to: 34 },
    { from: 37, to: 52 },
    { from: 55, to: 69 },
    { from: 72, to: 80 },
  ],
  platforms: [
    { col: 5, row: 8, length: 3 },
    { col: 23, row: 7, length: 3 },
    { col: 41, row: 8, length: 3 },
    { col: 59, row: 7, length: 3 },
    { col: 30, row: 5, length: 2, path: [{ col: 29, row: 5 }, { col: 33, row: 5 }], speed: 82 },
    { col: 63, row: 5, length: 2, path: [{ col: 61, row: 5 }, { col: 65, row: 5 }], speed: 92 },
  ],
  spikes: [
    { col: 7, row: 10 },
    { col: 26, row: 10 },
    { col: 44, row: 10 },
    { col: 62, row: 10 },
    { col: 76, row: 10 },
  ],
  playerStart: { col: 2, row: 10 },
  checkpoint: { col: 40, row: 10 },
  goal: { col: 77, row: 10 },
};

const fortress: LevelDefinition = {
  id: 'fortress',
  name: 'Lava Fortress',
  widthTiles: 88,
  heightTiles: 15,
  groundRow: 12,
  ground: [
    { from: 0, to: 15 },
    { from: 18, to: 32 },
    { from: 35, to: 50 },
    { from: 53, to: 68 },
    { from: 71, to: 88 },
  ],
  platforms: [
    { col: 4, row: 9, length: 3 },
    { col: 21, row: 8, length: 3 },
    { col: 39, row: 9, length: 3 },
    { col: 57, row: 8, length: 3 },
    { col: 75, row: 9, length: 3 },
    { col: 26, row: 5, length: 2, path: [{ col: 25, row: 5 }, { col: 29, row: 5 }], speed: 105 },
    { col: 61, row: 5, length: 2, path: [{ col: 59, row: 5 }, { col: 64, row: 5 }], speed: 112 },
  ],
  spikes: [
    { col: 6, row: 11 },
    { col: 23, row: 11 },
    { col: 41, row: 11 },
    { col: 59, row: 11 },
    { col: 77, row: 11 },
  ],
  playerStart: { col: 2, row: 11 },
  checkpoint: { col: 45, row: 11 },
  goal: { col: 85, row: 11 },
};

export const LEVELS: Readonly<Record<LevelId, LevelDefinition>> = Object.freeze({
  surface,
  cave,
  fortress,
});

export function getLevelDefinition(id: LevelId): LevelDefinition {
  const level = LEVELS[id];
  if (!level) throw new Error(`Unknown level id: ${String(id)}`);
  return level;
}

export function validateLevel(level: LevelDefinition): void {
  if (!level || typeof level !== 'object') throw new Error('Level definition is required.');
  if (!['surface', 'cave', 'fortress'].includes(level.id)) throw new Error('Level id is invalid.');
  if (!Number.isInteger(level.widthTiles) || level.widthTiles < 8) throw new Error(`${level.id}: widthTiles must be at least 8.`);
  if (!Number.isInteger(level.heightTiles) || level.heightTiles < 4) throw new Error(`${level.id}: heightTiles must be at least 4.`);
  if (!Number.isInteger(level.groundRow) || level.groundRow < 1 || level.groundRow >= level.heightTiles) {
    throw new Error(`${level.id}: groundRow is outside the level.`);
  }

  const spans = [...level.ground].sort((a, b) => a.from - b.from);
  if (spans.length === 0) throw new Error(`${level.id}: ground layout is empty.`);
  for (let i = 0; i < spans.length; i += 1) {
    const span = spans[i];
    if (!Number.isInteger(span.from) || !Number.isInteger(span.to) || span.from < 0 || span.to > level.widthTiles || span.from >= span.to) {
      throw new Error(`${level.id}: invalid ground span.`);
    }
    if (i > 0) {
      if (span.from < spans[i - 1].to) throw new Error(`${level.id}: ground spans overlap.`);
      if (span.from - spans[i - 1].to > 3) throw new Error(`${level.id}: ground gap exceeds three tiles.`);
    }
  }

  const isGroundedColumn = (col: number) => spans.some((span) => col >= span.from && col < span.to);
  const validatePoint = (point: TilePoint, label: string) => {
    if (!point || !Number.isInteger(point.col) || !Number.isInteger(point.row) ||
      point.col < 0 || point.col >= level.widthTiles || point.row < 0 || point.row >= level.heightTiles) {
      throw new Error(`${level.id}: ${label} has invalid tile coordinates.`);
    }
  };

  validatePoint(level.playerStart, 'playerStart');
  validatePoint(level.checkpoint, 'checkpoint');
  validatePoint(level.goal, 'goal');
  if (![level.playerStart, level.checkpoint, level.goal].every((point) => isGroundedColumn(point.col) && point.row === level.groundRow - 1)) {
    throw new Error(`${level.id}: start, checkpoint, and goal must sit on ground.`);
  }

  for (const spike of level.spikes) {
    validatePoint(spike, 'spike');
    if (!isGroundedColumn(spike.col) || spike.row !== level.groundRow - 1) throw new Error(`${level.id}: spike must sit on a ground tile.`);
  }

  for (const platform of level.platforms) {
    if (!Number.isInteger(platform.col) || !Number.isInteger(platform.row) ||
      !Number.isInteger(platform.length) || platform.length < 1 ||
      platform.col < 0 || platform.col + platform.length > level.widthTiles ||
      platform.row < 0 || platform.row >= level.groundRow) {
      throw new Error(`${level.id}: platform has invalid tile coordinates.`);
    }
    if (platform.path) {
      if (platform.path.length < 2) throw new Error(`${level.id}: moving platform path needs at least two points.`);
      if (!Number.isFinite(platform.speed) || (platform.speed ?? 0) <= 0) throw new Error(`${level.id}: moving platform speed must be positive.`);
      for (const point of platform.path) {
        validatePoint(point, 'platform path point');
        if (point.row >= level.groundRow) throw new Error(`${level.id}: platform path must remain above the ground.`);
      }
    }
  }
}

for (const level of Object.values(LEVELS)) validateLevel(level);