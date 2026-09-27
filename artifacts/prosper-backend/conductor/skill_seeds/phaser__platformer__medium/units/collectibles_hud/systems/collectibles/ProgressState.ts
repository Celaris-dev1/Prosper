export type CollectibleKind = 'crystal' | 'heart';

export interface ProgressSnapshot {
  score: number;
  crystals: number;
  lives: number;
  level: string;
  collectedIds: string[];
}

export interface ProgressStateOptions {
  score?: number;
  crystals?: number;
  lives?: number;
  maxLives?: number;
  level?: string;
  collectedIds?: Iterable<string>;
}

const MAX_COUNTER = 2_147_483_647;
const DEFAULT_MAX_LIVES = 9;

function clampInteger(value: unknown, minimum: number, maximum: number, fallback: number): number {
  if (typeof value !== 'number' || !Number.isFinite(value)) return fallback;
  return Math.min(maximum, Math.max(minimum, Math.floor(value)));
}

function validId(value: unknown): value is string {
  return typeof value === 'string' && value.trim().length > 0 && value.length <= 160;
}

export class ProgressState {
  private _score: number;
  private _crystals: number;
  private _lives: number;
  private _level: string;
  private readonly _maxLives: number;
  private readonly _collectedIds = new Set<string>();

  constructor(options: ProgressStateOptions = {}) {
    this._maxLives = clampInteger(options.maxLives, 1, 99, DEFAULT_MAX_LIVES);
    this._score = clampInteger(options.score, 0, MAX_COUNTER, 0);
    this._crystals = clampInteger(options.crystals, 0, MAX_COUNTER, 0);
    this._lives = clampInteger(options.lives, 0, this._maxLives, this._maxLives);
    this._level = typeof options.level === 'string' && options.level.trim()
      ? options.level.trim().slice(0, 80)
      : 'surface';

    if (options.collectedIds && Symbol.iterator in Object(options.collectedIds)) {
      for (const id of options.collectedIds) {
        if (validId(id)) this._collectedIds.add(id);
      }
    }
  }

  get score(): number { return this._score; }
  get crystals(): number { return this._crystals; }
  get lives(): number { return this._lives; }
  get maxLives(): number { return this._maxLives; }
  get level(): string { return this._level; }
  get isGameOver(): boolean { return this._lives === 0; }

  setLevel(level: unknown): boolean {
    if (typeof level !== 'string' || !level.trim() || level.length > 80) return false;
    this._level = level.trim();
    return true;
  }

  hasCollected(id: unknown): boolean {
    return validId(id) && this._collectedIds.has(id);
  }

  markCollected(id: unknown): boolean {
    if (!validId(id) || this._collectedIds.has(id)) return false;
    this._collectedIds.add(id);
    return true;
  }

  addCrystal(scoreValue = 10): void {
    this._crystals = clampInteger(this._crystals + 1, 0, MAX_COUNTER, MAX_COUNTER);
    this._score = clampInteger(this._score + clampInteger(scoreValue, 0, MAX_COUNTER, 10), 0, MAX_COUNTER, MAX_COUNTER);
  }

  addLife(amount = 1): void {
    this._lives = clampInteger(this._lives + clampInteger(amount, 0, this._maxLives, 1), 0, this._maxLives, this._maxLives);
  }

  loseLife(amount = 1): void {
    this._lives = clampInteger(this._lives - clampInteger(amount, 0, this._maxLives, 1), 0, this._maxLives, 0);
  }

  snapshot(): ProgressSnapshot {
    return {
      score: this._score,
      crystals: this._crystals,
      lives: this._lives,
      level: this._level,
      collectedIds: [...this._collectedIds],
    };
  }

  restore(snapshot: unknown): boolean {
    if (!snapshot || typeof snapshot !== 'object' || Array.isArray(snapshot)) return false;
    const candidate = snapshot as Partial<ProgressSnapshot>;
    if (
      typeof candidate.score !== 'number' || !Number.isFinite(candidate.score) ||
      typeof candidate.crystals !== 'number' || !Number.isFinite(candidate.crystals) ||
      typeof candidate.lives !== 'number' || !Number.isFinite(candidate.lives) ||
      typeof candidate.level !== 'string' || candidate.level.length > 80 ||
      !Array.isArray(candidate.collectedIds) ||
      candidate.collectedIds.some((id) => !validId(id))
    ) return false;

    this._score = clampInteger(candidate.score, 0, MAX_COUNTER, this._score);
    this._crystals = clampInteger(candidate.crystals, 0, MAX_COUNTER, this._crystals);
    this._lives = clampInteger(candidate.lives, 0, this._maxLives, this._lives);
    this._level = candidate.level.trim() || this._level;
    this._collectedIds.clear();
    for (const id of candidate.collectedIds) this._collectedIds.add(id);
    return true;
  }
}