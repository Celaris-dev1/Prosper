/**
 * Storage adapter with graceful degradation:
 *  - private-mode / disabled localStorage -> session-only in-memory storage
 *  - quota-exceeded or security errors on write -> keep value in memory only
 * All consumers go through this class; they never touch localStorage directly.
 */
import { STORAGE_KEYS, STORAGE_VERSION } from './schema';

/** Minimal storage interface (matches localStorage's surface). */
export interface KeyValueStorage {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

/** In-memory fallback used when localStorage is unavailable or denied. */
export class MemoryStorage implements KeyValueStorage {
  private map = new Map<string, string>();
  getItem(key: string): string | null {
    return this.map.has(key) ? (this.map.get(key) as string) : null;
  }
  setItem(key: string, value: string): void {
    this.map.set(key, value);
  }
  removeItem(key: string): void {
    this.map.delete(key);
  }
}

export type StorageMode = 'persistent' | 'session-only';

export interface StorageWriteResult {
  ok: boolean;
  /** True when the value only lives in memory for this session. */
  degraded: boolean;
  error?: string;
}

export class SafeStorage {
  private backend: KeyValueStorage;
  private mode: StorageMode;
  /** Keys that failed to persist (quota/security) — tracked so we don't retry-spam. */
  private failedKeys = new Set<string>();

  constructor(backend?: KeyValueStorage) {
    if (backend) {
      this.backend = backend;
      this.mode = 'persistent';
    } else if (storageAvailable()) {
      this.backend = (globalThis as any).localStorage as KeyValueStorage;
      this.mode = 'persistent';
    } else {
      // Private mode, storage denied, or SSR: degrade to session-only memory.
      this.backend = new MemoryStorage();
      this.mode = 'session-only';
    }
  }

  /** Current persistence mode (for HUD/debug display). */
  getMode(): StorageMode {
    return this.mode;
  }

  /** True when writes actually reach localStorage. */
  isPersistent(): boolean {
    return this.mode === 'persistent';
  }

  /** Read a raw string; returns null when absent or unreadable. */
  readRaw(key: string): string | null {
    try {
      return this.backend.getItem(key);
    } catch {
      // SecurityError (e.g. sandboxed iframe): switch to memory.
      this.degradeToMemory();
      return null;
    }
  }

  /** Parse JSON safely; returns undefined on any parse failure. */
  readJSON(key: string): unknown {
    const raw = this.readRaw(key);
    if (raw === null || raw === undefined) return undefined;
    try {
      return JSON.parse(raw);
    } catch {
      return undefined;
    }
  }

  /** Write JSON; catches quota-exceeded and security errors. */
  writeJSON(key: string, value: unknown): StorageWriteResult {
    let serialized: string;
    try {
      serialized = JSON.stringify(value);
    } catch {
      return { ok: false, degraded: true, error: 'stringify-failed' };
    }
    try {
      this.backend.setItem(key, serialized);
      this.failedKeys.delete(key);
      return { ok: true, degraded: this.mode === 'session-only' };
    } catch (err) {
      // QuotaExceededError or SecurityError: degrade this key to memory.
      const msg = err instanceof Error ? err.message : String(err);
      this.failedKeys.add(key);
      if (this.mode === 'persistent') {
        // Copy what we can into memory so the session still works.
        this.degradeToMemory();
        try {
          this.backend.setItem(key, serialized);
        } catch {
          /* memory writes never fail */
        }
      }
      return { ok: false, degraded: true, error: msg };
    }
  }

  /** Remove a key. */
  remove(key: string): void {
    try {
      this.backend.removeItem(key);
    } catch {
      this.degradeToMemory();
    }
  }

  /** True when this key previously failed to persist. */
  hasFailedKey(key: string): boolean {
    return this.failedKeys.has(key);
  }

  /** Swap the backend for in-memory storage (used on security errors). */
  private degradeToMemory(): void {
    if (this.mode === 'session-only') return;
    const memory = new MemoryStorage();
    // Best-effort copy of our keys so the session keeps its data.
    for (const key of Object.values(STORAGE_KEYS)) {
      try {
        const v = (globalThis as any).localStorage?.getItem(key);
        if (typeof v === 'string') memory.setItem(key, v);
      } catch {
        /* ignore */
      }
    }
    this.backend = memory;
    this.mode = 'session-only';
  }
}

/** Probe whether localStorage is usable at all (private mode returns false). */
export function storageAvailable(): boolean {
  try {
    const ls = (globalThis as any).localStorage;
    if (!ls || typeof ls.setItem !== 'function') return false;
    const probe = `__bastion_probe_${Date.now()}`;
    ls.setItem(probe, '1');
    ls.removeItem(probe);
    return true;
  } catch {
    return false;
  }
}

/** Wipe all Bastion Pass keys (used by a "reset data" option). */
export function clearAllPersisted(storage: SafeStorage): void {
  for (const key of Object.values(STORAGE_KEYS)) {
    storage.remove(key);
  }
}

export { STORAGE_KEYS, STORAGE_VERSION };