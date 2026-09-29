import { LevelData, LevelConfig, Span, PlatformDef, Point, EnemyDef } from './LevelManager';

/**
 * MapLoader — parses and validates level map data (Tiled-style JSON or the
 * built-in level_config.json shape). On any parse/validation failure it logs
 * the error and falls back to a small, guaranteed-safe default level so the
 * game always boots.
 */
export class MapLoader {
  private cache: LevelData[] = [];

  constructor(private tileSize: number = 64) {}

  /** Load levels from a parsed JSON config object. Returns validated levels. */
  loadFromConfig(config: unknown): LevelData[] {
    try {
      const parsed = this.parseConfig(config);
      const levels = parsed.map((l) => this.validate(l));
      if (levels.length === 0) throw new Error('no levels in config');
      this.cache = levels;
      return levels;
    } catch (err) {
      console.error('[MapLoader] config parse failed, using fallback level:', err);
      this.cache = [MapLoader.fallbackLevel()];
      return [...this.cache];
    }
  }

  /** Load levels from a raw JSON string. */
  loadFromJson(json: string): LevelData[] {
    let parsed: unknown;
    try {
      parsed = JSON.parse(json);
    } catch (err) {
      console.error('[MapLoader] invalid JSON:', err);
      this.cache = [MapLoader.fallbackLevel()];
      return [...this.cache];
    }
    return this.loadFromConfig(parsed);
  }

  getLevels(): LevelData[] {
    return this.cache.length ? [...this.cache] : [MapLoader.fallbackLevel()];
  }

  private parseConfig(config: unknown): LevelData[] {
    if (config === null || typeof config !== 'object') {
      throw new Error('config is not an object');
    }
    const cfg = config as LevelConfig;
    if (!Array.isArray(cfg.levels) || cfg.levels.length === 0) {
      throw new Error('config.levels missing or empty');
    }
    return cfg.levels.map((raw) => this.parseLevel(raw));
  }

  private parseLevel(raw: unknown): LevelData {
    if (raw === null || typeof raw !== 'object') throw new Error('level entry is not an object');
    const l = raw as Record<string, unknown>;
    const num = (v: unknown, name: string): number => {
      const n = Number(v);
      if (!Number.isFinite(n)) throw new Error(`level field "${name}" is not a finite number`);
      return n;
    };
    const int = (v: unknown, name: string): number => {
      const n = num(v, name);
      if (!Number.isInteger(n)) throw new Error(`level field "${name}" is not an integer`);
      return n;
    };
    const spanArr = (v: unknown, name: string): Span[] => {
      if (!Array.isArray(v)) throw new Error(`level field "${name}" is not an array`);
      return v.map((s: Record<string, unknown>) => ({
        from: int(s.from, `${name}.from`),
        to: int(s.to, `${name}.to`),
      }));
    };
    const pointArr = (v: unknown, name: string): Point[] => {
      if (!Array.isArray(v)) throw new Error(`level field "${name}" is not an array`);
      return v.map((p: Record<string, unknown>) => ({
        col: int(p.col, `${name}.col`),
        row: int(p.row, `${name}.row`),
      }));
    };
    return {
      name: typeof l.name === 'string' && l.name.length > 0 ? l.name.slice(0, 64) : 'Unnamed',
      widthTiles: int(l.widthTiles, 'widthTiles'),
      heightTiles: int(l.heightTiles, 'heightTiles'),
      groundRow: int(l.groundRow, 'groundRow'),
      ground: spanArr(l.ground, 'ground'),
      platforms: Array.isArray(l.platforms)
        ? (l.platforms as Record<string, unknown>[]).map((p) => ({
            row: int(p.row, 'platforms.row'),
            col: int(p.col, 'platforms.col'),
            len: int(p.len, 'platforms.len'),
          }))
        : [],
      spikes: Array.isArray(l.spikes) ? (l.spikes as unknown[]).map((c) => int(c, 'spikes')) : [],
      gems: pointArr(l.gems ?? l.coins, 'gems'),
      enemies: Array.isArray(l.enemies)
        ? (l.enemies as Record<string, unknown>[]).map((e) => ({
            col: int(e.col, 'enemies.col'),
            minCol: int(e.minCol, 'enemies.minCol'),
            maxCol: int(e.maxCol, 'enemies.maxCol'),
          }))
        : [],
      playerStart: {
        col: int((l.playerStart as Record<string, unknown>)?.col, 'playerStart.col'),
        row: int((l.playerStart as Record<string, unknown>)?.row, 'playerStart.row'),
      },
      flag: {
        col: int((l.flag as Record<string, unknown>)?.col, 'flag.col'),
        row: int((l.flag as Record<string, unknown>)?.row, 'flag.row'),
      },
    };
  }

  /** Throws on structurally broken or unwinnable layouts. */
  validate(level: LevelData): LevelData {
    const { name } = level;
    if (level.widthTiles < 10 || level.widthTiles > 1000) throw new Error(`${name}: bad widthTiles`);
    if (level.heightTiles < 5 || level.heightTiles > 100) throw new Error(`${name}: bad heightTiles`);
    if (level.groundRow <= 0 || level.groundRow >= level.heightTiles) throw new Error(`${name}: bad groundRow`);
    const sorted = [...level.ground].sort((a, b) => a.from - b.from);
    for (let i = 1; i < sorted.length; i++) {
      const gap = sorted[i].from - sorted[i - 1].to;
      if (gap > 3) throw new Error(`${name}: gap of ${gap} tiles at column ${sorted[i - 1].to}`);
    }
    const onGround = (col: number) => sorted.some((s) => col >= s.from && col < s.to);
    for (const c of level.spikes) {
      const span = sorted.find((s) => c >= s.from && c < s.to);
      if (!span) throw new Error(`${name}: spike at column ${c} is over a pit`);
      const nearPit =
        (span.from > 0 && c - span.from < 3) ||
        (span.to < level.widthTiles && span.to - 1 - c < 3);
      if (nearPit) throw new Error(`${name}: spike at column ${c} within 3 tiles of a pit edge`);
    }
    for (const e of level.enemies) {
      const hit = level.spikes.find((c) => c >= e.minCol && c <= e.maxCol);
      if (hit !== undefined) throw new Error(`${name}: enemy patrol crosses spike column ${hit}`);
    }
    if (!onGround(level.playerStart.col) || !onGround(level.flag.col)) {
      throw new Error(`${name}: start and flag must stand on ground`);
    }
    return level;
  }

  /** Minimal guaranteed-playable level used when parsing fails. */
  static fallbackLevel(): LevelData {
    return {
      name: 'Safe Meadow (fallback)',
      widthTiles: 40,
      heightTiles: 9,
      groundRow: 7,
      ground: [{ from: 0, to: 40 }],
      platforms: [{ row: 5, col: 10, len: 3 }],
      spikes: [],
      gems: [
        { col: 5, row: 6 }, { col: 10, row: 4 }, { col: 11, row: 4 },
        { col: 12, row: 4 }, { col: 20, row: 6 },
      ],
      enemies: [{ col: 25, minCol: 22, maxCol: 28 }],
      playerStart: { col: 2, row: 6 },
      flag: { col: 36, row: 6 },
    };
  }
}