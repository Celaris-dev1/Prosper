// Local persistence for collected gems. Validates every load against a
// strict schema so tampered/corrupt localStorage cannot inflate the score.
import type { CollectibleConfig } from './CollectibleManager';

export interface CollectibleSaveState {
  schemaVersion: number;
  levelId: string;
  collectedIds: string[];
  score: number;
}

const ID_PATTERN = /^gem_[A-Za-z0-9_-]{1,61}$/;

export function isValidGemId(id: unknown, config: CollectibleConfig): id is string {
  if (typeof id !== 'string') return false;
  if (id.length > config.maxIdLength) return false;
  return ID_PATTERN.test(id);
}

export class SaveHandler {
  constructor(private config: CollectibleConfig) {}

  private storageKey(levelId: string): string {
    return `${this.config.save.storageKey}.${levelId}`;
  }

  save(state: CollectibleSaveState): void {
    try {
      const payload: CollectibleSaveState = {
        schemaVersion: this.config.save.schemaVersion,
        levelId: state.levelId,
        collectedIds: state.collectedIds.filter((id) => isValidGemId(id, this.config)),
        score: Number.isFinite(state.score) ? Math.max(0, Math.floor(state.score)) : 0,
      };
      window.localStorage.setItem(this.storageKey(state.levelId), JSON.stringify(payload));
    } catch {
      // Storage may be unavailable (private mode); persistence is best-effort.
    }
  }

  load(levelId: string): CollectibleSaveState | null {
    try {
      const raw = window.localStorage.getItem(this.storageKey(levelId));
      if (!raw) return null;
      const parsed: unknown = JSON.parse(raw);
      if (typeof parsed !== 'object' || parsed === null) return null;
      const obj = parsed as Record<string, unknown>;
      if (obj.schemaVersion !== this.config.save.schemaVersion) return null;
      if (typeof obj.levelId !== 'string' || obj.levelId !== levelId) return null;
      if (!Array.isArray(obj.collectedIds)) return null;
      const seen = new Set<string>();
      const collectedIds: string[] = [];
      for (const id of obj.collectedIds) {
        if (isValidGemId(id, this.config) && !seen.has(id)) {
          seen.add(id);
          collectedIds.push(id);
        }
      }
      const score = typeof obj.score === 'number' && Number.isFinite(obj.score) ? Math.max(0, Math.floor(obj.score)) : 0;
      return { schemaVersion: this.config.save.schemaVersion, levelId, collectedIds, score };
    } catch {
      return null;
    }
  }

  clear(levelId: string): void {
    try {
      window.localStorage.removeItem(this.storageKey(levelId));
    } catch {
      // best-effort
    }
  }
}