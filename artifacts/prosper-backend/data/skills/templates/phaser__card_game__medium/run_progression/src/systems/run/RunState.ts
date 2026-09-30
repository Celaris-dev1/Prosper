/**
 * RunState — serializable run state with validation and corruption fallback.
 * A corrupted persisted run falls back to a fresh run with a logged warning.
 */
import { RunEvents } from './RunEvents';

export const RUN_STATE_VERSION = 1;
export const RUN_STORAGE_KEY = 'gravehand.run.v1';

export type RunPhase = 'idle' | 'in_battle' | 'reward' | 'victory' | 'defeat';

export interface RunStateSnapshot {
  version: number;
  runId: string;
  phase: RunPhase;
  battleIndex: number;       // 0-based index into the battle chain
  battleCount: number;       // total battles in the chain (last is boss)
  deck: string[];            // card ids
  playerHp: number;
  playerMaxHp: number;
  exhaustedPool: string[];   // card ids already offered as rewards
}

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export class RunStateError extends Error {}

export class RunState {
  readonly events: RunEvents;
  private storage: StorageLike | null;
  private snap: RunStateSnapshot;

  constructor(events?: RunEvents, storage?: StorageLike | null) {
    this.events = events ?? new RunEvents();
    this.storage = storage ?? null;
    const loaded = this.storage ? this.tryLoad(this.storage) : null;
    this.snap = loaded ?? RunState.fresh();
  }

  static fresh(): RunStateSnapshot {
    return {
      version: RUN_STATE_VERSION,
      runId: RunState.newRunId(),
      phase: 'idle',
      battleIndex: 0,
      battleCount: 0,
      deck: [],
      playerHp: 0,
      playerMaxHp: 0,
      exhaustedPool: [],
    };
  }

  private static newRunId(): string {
    return 'run_' + Math.random().toString(36).slice(2, 10) + Date.now().toString(36);
  }

  /** Load + validate persisted state; on any corruption, warn and return null. */
  private tryLoad(storage: StorageLike): RunStateSnapshot | null {
    let raw: string | null = null;
    try {
      raw = storage.getItem(RUN_STORAGE_KEY);
    } catch (err) {
      console.warn('[RunState] storage read failed; starting fresh run', err);
      return null;
    }
    if (!raw) return null;
    let parsed: unknown;
    try {
      parsed = JSON.parse(raw);
    } catch (err) {
      console.warn('[RunState] corrupted run JSON; starting fresh run', err);
      this.events.emit('run:corrupted', { reason: 'invalid_json' });
      return null;
    }
    if (!RunState.validate(parsed)) {
      console.warn('[RunState] corrupted run payload; starting fresh run', parsed);
      this.events.emit('run:corrupted', { reason: 'schema_mismatch' });
      return null;
    }
    return parsed as RunStateSnapshot;
  }

  static validate(data: unknown): data is RunStateSnapshot {
    if (typeof data !== 'object' || data === null) return false;
    const d = data as Record<string, unknown>;
    if (d.version !== RUN_STATE_VERSION) return false;
    if (typeof d.runId !== 'string' || d.runId.length === 0) return false;
    const phases = ['idle', 'in_battle', 'reward', 'victory', 'defeat'];
    if (typeof d.phase !== 'string' || !phases.includes(d.phase)) return false;
    if (!Number.isInteger(d.battleIndex) || (d.battleIndex as number) < 0) return false;
    if (!Number.isInteger(d.battleCount) || (d.battleCount as number) < 0) return false;
    if ((d.battleIndex as number) > (d.battleCount as number)) return false;
    if (!Array.isArray(d.deck) || d.deck.some((c) => typeof c !== 'string')) return false;
    if (!Array.isArray(d.exhaustedPool) || d.exhaustedPool.some((c) => typeof c !== 'string')) return false;
    if (!Number.isInteger(d.playerHp) || (d.playerHp as number) < 0) return false;
    if (!Number.isInteger(d.playerMaxHp) || (d.playerMaxHp as number) <= 0) return false;
    if ((d.playerHp as number) > (d.playerMaxHp as number)) return false;
    return true;
  }

  // ---- accessors ----
  get snapshot(): Readonly<RunStateSnapshot> { return this.snap; }
  get runId(): string { return this.snap.runId; }
  get phase(): RunPhase { return this.snap.phase; }
  get battleIndex(): number { return this.snap.battleIndex; }
  get battleCount(): number { return this.snap.battleCount; }
  get deck(): readonly string[] { return this.snap.deck; }
  get exhaustedPool(): readonly string[] { return this.snap.exhaustedPool; }
  get playerHp(): number { return this.snap.playerHp; }
  get playerMaxHp(): number { return this.snap.playerMaxHp; }

  isBossBattle(): boolean {
    return this.snap.battleCount > 0 && this.snap.battleIndex === this.snap.battleCount - 1;
  }

  // ---- mutations (each persists) ----
  startRun(deck: string[], playerMaxHp: number, battleCount: number): void {
    if (!Array.isArray(deck) || deck.length === 0) throw new RunStateError('deck must be non-empty');
    if (!Number.isInteger(playerMaxHp) || playerMaxHp <= 0) throw new RunStateError('playerMaxHp must be positive');
    if (!Number.isInteger(battleCount) || battleCount < 1) throw new RunStateError('battleCount must be >= 1');
    this.snap = {
      version: RUN_STATE_VERSION,
      runId: RunState.newRunId(),
      phase: 'in_battle',
      battleIndex: 0,
      battleCount,
      deck: [...deck],
      playerHp: playerMaxHp,
      playerMaxHp,
      exhaustedPool: [],
    };
    this.persist();
    this.events.emit('run:started', { runId: this.snap.runId, battleCount });
  }

  setPhase(phase: RunPhase): void {
    this.snap.phase = phase;
    this.persist();
  }

  setPlayerHp(hp: number): void {
    const clamped = Math.max(0, Math.min(this.snap.playerMaxHp, Math.floor(hp)));
    this.snap.playerHp = clamped;
    this.persist();
  }

  addCardToDeck(cardId: string): void {
    if (typeof cardId !== 'string' || cardId.length === 0) throw new RunStateError('cardId must be a non-empty string');
    this.snap.deck = [...this.snap.deck, cardId];
    this.persist();
  }

  markOffered(cardIds: string[]): void {
    const set = new Set(this.snap.exhaustedPool);
    for (const id of cardIds) set.add(id);
    this.snap.exhaustedPool = [...set];
    this.persist();
  }

  /** Advance to the next battle. Returns true if a next battle exists. */
  advanceBattle(): boolean {
    if (this.snap.battleIndex >= this.snap.battleCount - 1) return false;
    this.snap.battleIndex += 1;
    this.snap.phase = 'in_battle';
    this.persist();
    return true;
  }

  /** Force-reset to a fresh run (used on corruption or manual restart). */
  reset(): RunStateSnapshot {
    this.snap = RunState.fresh();
    this.persist();
    this.events.emit('run:reset', { runId: this.snap.runId });
    return this.snap;
  }

  private persist(): void {
    if (!this.storage) return;
    try {
      this.storage.setItem(RUN_STORAGE_KEY, JSON.stringify(this.snap));
    } catch (err) {
      console.warn('[RunState] persist failed (continuing in memory)', err);
    }
  }
}